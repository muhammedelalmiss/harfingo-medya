"""Git'teki haftalık içerik paketini okur (yan etkisiz, yalnızca ayrıştırma).

Haftalık içerik görevi buluttan sunucuya doğrudan ulaşamaz; tek kanalı GitHub'dır. Bu yüzden depo bir "gelen kutusu"dur:
  gunN/gun.json                      → bulmacalar (şablon alanlarıyla)
  instagram/gunler/YYYY-AA-GG.txt    → o günün paylaşımları
  instagram/plan-YYYY-AA-GG.json     → haftalık plan (Telegram onayı bu dosyanın özetine bağlıdır)
  instagram/onay-ek.json             → sohbette verilen tek tek onaylar
  instagram/buffer-devir.json        → Buffer'a devredilen (sunucunun paylaşmayacağı) günler
Sunucudaki içe aktarıcı (ice_aktar.py) bunları doğrulayıp veritabanına yazar; veritabanı tek doğru kaynaktır.
"""
import glob
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, time
from pathlib import Path

from .. import metin

ROL = {'answer': 'cevap_story', 'hardstory': 'story_sorusu', 'hard': 'gunun_sorusu'}
SERI = {'hard': 'gunun_sorusu', 'hardstory': 'story_sorusu'}


@dataclass
class Bulmaca:
    kaynak: str            # gun8/gun.json#reel1
    seri: str
    format: str
    no: int | None
    cevap: str
    ipucu: str | None
    il_plaka: int | None
    baslik: str | None
    veri: dict

    @property
    def cevap_sade(self):
        return metin.sade(self.cevap)


@dataclass
class Paylasim:
    tarih: date
    saat: time
    tur: str
    medya_yolu: str
    alt_metin: str
    aciklama: str
    kaynak: str
    rol: str = 'diger'
    bulmaca_kaynak: str | None = None
    icerik_hash: str = ''


@dataclass
class Onay:
    tarih: date
    kaynak: str
    gecerli: bool
    plan_hash: str | None = None


@dataclass
class Paket:
    bulmacalar: list = field(default_factory=list)
    paylasimlar: list = field(default_factory=list)
    onaylar: list = field(default_factory=list)
    uyarilar: list = field(default_factory=list)


def _json(p, v):
    try:
        return json.loads(Path(p).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return v


def bulmaca_kaydi(gun, anahtar, c):
    """gun.json içindeki tek kayıt → Bulmaca (bulmaca olmayan türlerde None)."""
    if not isinstance(c, dict) or not c.get('answer'):
        return None
    kind = str(c.get('kind', ''))
    if kind.startswith('bb_'):
        seri = 'bul_bakalim'
    elif kind in SERI:
        seri = SERI[kind]
    else:
        return None
    no = c.get('no') if seri != 'story_sorusu' else None
    if seri != 'story_sorusu' and not isinstance(no, int):
        return None
    ipucu = c.get('hint') or f"{len(c['answer'].replace(' ', ''))} harf"
    return Bulmaca(kaynak=f'{gun}/gun.json#{anahtar}', seri=seri, format=kind, no=no, cevap=c['answer'],
                   ipucu=ipucu, il_plaka=c.get('plate'), baslik=c.get('title'), veri=c)


def gun_txt(yol):
    """instagram/gunler/<tarih>.txt → [Paylasim] (harfingo-igyayin ile aynı biçim)."""
    tarih = date.fromisoformat(Path(yol).stem)
    out = []
    for blok in re.split(r'^(?==== )', Path(yol).read_text(encoding='utf-8'), flags=re.M):
        if not blok.startswith('=== '):
            continue
        bas, _, govde = blok.partition('\n')
        p = [x.strip() for x in bas[4:].split('|')]
        if len(p) < 3 or not re.fullmatch(r'\d\d:\d\d', p[0]):
            continue
        alt = next((x[4:].strip() for x in p[3:] if x.startswith('alt:')), '')
        h, m = map(int, p[0].split(':'))
        out.append(Paylasim(tarih=tarih, saat=time(h, m), tur=p[1].lower(), medya_yolu=p[2], alt_metin=alt,
                            aciklama=govde.strip(), kaynak=f'instagram/gunler/{Path(yol).name}'))
    return out


def _dosya_ozeti(repo, yol):
    try:
        return hashlib.sha256((repo / yol).read_bytes()).hexdigest()[:16]
    except OSError:
        return 'yok'


def oku(repo, bot_onay=None, baslangic=None):
    """Depodaki paketi okur. bot_onay: harfingo-bot'un {hafta: {onay, oz}} durumu (yoksa Telegram onayı sayılmaz)."""
    repo = Path(repo); pk = Paket()
    gunjson = {}
    for f in sorted(glob.glob(str(repo / 'gun*' / 'gun.json'))):
        gun = Path(f).parent.name
        g = _json(f, None)
        if not isinstance(g, dict):
            pk.uyarilar.append(f'{gun}/gun.json okunamadı'); continue
        gunjson[gun] = g
        for anahtar, c in g.items():
            b = bulmaca_kaydi(gun, anahtar, c)
            if b:
                pk.bulmacalar.append(b)
    for f in sorted(glob.glob(str(repo / 'instagram' / 'gunler' / '*.txt'))):
        try:
            liste = gun_txt(f)
        except ValueError:
            pk.uyarilar.append(f'{Path(f).name}: tarih/biçim okunamadı'); continue
        if baslangic and liste and liste[0].tarih < baslangic:
            continue
        for p in liste:
            m = re.match(r'^(gun\d+)/(\w+)\.\w+$', p.medya_yolu)
            if m:
                c = gunjson.get(m.group(1), {}).get(m.group(2))
                if isinstance(c, dict):
                    kind = str(c.get('kind', ''))
                    p.rol = 'bul_bakalim' if kind.startswith('bb_') else ROL.get(kind, 'diger')
                    if bulmaca_kaydi(m.group(1), m.group(2), c):
                        p.bulmaca_kaynak = f'{m.group(1)}/gun.json#{m.group(2)}'
            if not (repo / p.medya_yolu).is_file():
                pk.uyarilar.append(f'{p.tarih} {p.saat:%H:%M}: medya dosyası yok ({p.medya_yolu})')
            p.icerik_hash = hashlib.sha256('\x1f'.join(
                [p.tur, p.medya_yolu, p.alt_metin, p.aciklama, _dosya_ozeti(repo, p.medya_yolu)]).encode()).hexdigest()[:16]
            pk.paylasimlar.append(p)
    # onaylar: önce Buffer devri (paylaşılmaz), sonra sohbet, sonra Telegram haftası
    gunler = {p.tarih for p in pk.paylasimlar}
    buffer = {date.fromisoformat(t) for t in _json(repo / 'instagram' / 'buffer-devir.json', {}).get('gunler', [])}
    sohbet = {date.fromisoformat(t) for t in _json(repo / 'instagram' / 'onay-ek.json', {}).get('gunler', [])}
    tg = {}
    for f in sorted((repo / 'instagram').glob('plan-*.json')):
        try:
            ham = f.read_bytes(); plan = json.loads(ham)
        except (OSError, ValueError):
            pk.uyarilar.append(f'{f.name} okunamadı'); continue
        hafta = f.stem[5:]; oz = hashlib.sha256(ham).hexdigest()[:16]
        b = (bot_onay or {}).get(hafta, {})
        for g in plan.get('gunler', []):
            try:
                t = date.fromisoformat(g.get('tarih', ''))
            except ValueError:
                continue
            tg.setdefault(t, Onay(t, f'telegram:{hafta}', bool(b.get('onay')) and b.get('oz') == oz, oz))
    for t in sorted(gunler | sohbet | set(tg)):
        if t in buffer:
            pk.onaylar.append(Onay(t, 'buffer', False))
        elif t in sohbet:
            pk.onaylar.append(Onay(t, 'sohbet', True))
        elif t in tg:
            pk.onaylar.append(tg[t])
        else:
            pk.onaylar.append(Onay(t, 'plan yok', False))
    return pk
