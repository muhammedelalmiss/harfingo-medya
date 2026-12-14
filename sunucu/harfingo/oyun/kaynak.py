"""Oyun içeriği kaynaklarını ayrıştırır (yan etkisiz).

  taban    : sunucu/icerik/levels.json (git) — levelTiers, dailyCity, dailyData, dictionary
  uretilen : /var/lib/harfingo-icerik/gunluk.json — gece üretilen Günün Şehri bulmacaları (il başına en son set)
Bulmaca satırı: [harfler, genişlik, yükseklik, [[kelime, x, y, dikey], ...], [bonus...], tohum, (kimlik)]
"""
import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .. import ayar

def taban_yolu():
    return ayar.REPO / 'sunucu' / 'icerik' / 'levels.json'


def uretilen_yolu():
    return Path(os.environ.get('HARFINGO_ICERIK_DURUM', '/var/lib/harfingo-icerik')) / 'gunluk.json'


def yayindaki_yolu():
    return Path(os.environ.get('HARFINGO_YAYIN', '/opt/harfingo/yayin')) / 'levels.json'


def iller_yolu():
    return ayar.REPO / 'sunucu' / 'tools' / 'iller.json'


GOVDE = ('levelTiers', 'dailyCity', 'dailyData', 'dictionary')
HAVUZLAR = ('wordle', 'duello')  # isteğe bağlı kelime havuzları (sözlükten sonra)


@dataclass
class Bulmaca:
    kimlik: str
    tur: str               # seviye | gunun_sehri | gunluk
    kaynak: str            # taban | uretilen
    il: int | None
    grup: int | None
    sira: int
    bolum_sira: int | None
    gecerli_gun: date | None
    satir: list

    @property
    def harfler(self):
        return self.satir[0]

    @property
    def harf_anahtari(self):
        return ''.join(sorted(self.satir[0]))

    @property
    def tohum(self):
        return self.satir[5] if len(self.satir) > 5 and self.satir[5] else None

    def kelimeler(self):
        """[(kelime, rol, sira, x, y, dikey)]"""
        out = [(g[0], 'izgara', i, int(g[1]), int(g[2]), g[3] is True) for i, g in enumerate(self.satir[3])]
        out += [(str(b), 'bonus', i, None, None, None) for i, b in enumerate(self.satir[4])]
        return out


def taban_bulmacalari(doc):
    out = []
    for bs, (plaka, tiers) in enumerate(doc['levelTiers'].items()):
        for t, lst in enumerate(tiers):
            for i, r in enumerate(lst):
                kimlik = r[6] if len(r) > 6 and isinstance(r[6], str) and r[6] else f'{plaka}.{t}.{i}'
                out.append(Bulmaca(kimlik, 'seviye', 'taban', int(plaka), t, i, bs, None, r))
    for bs, (plaka, lst) in enumerate(doc['dailyCity'].items()):
        for i, r in enumerate(lst):
            out.append(Bulmaca(f'sehir:{plaka}:{i}', 'gunun_sehri', 'taban', int(plaka), i, i, bs, None, r))
    for i, r in enumerate(doc['dailyData']):
        out.append(Bulmaca(f'gunluk:{i}', 'gunluk', 'taban', None, None, i, None, None, r))
    return out


def uretilen_bulmacalar(durum):
    out = []
    for plaka, v in (durum or {}).get('iller', {}).items():
        if len(v.get('seviyeler', [])) != 3:
            continue
        gun = date.fromisoformat(v['gun'])
        for i, r in enumerate(v['seviyeler']):
            out.append(Bulmaca(f'uretilen:{plaka}:{gun.isoformat()}:{i}', 'gunun_sehri', 'uretilen', int(plaka), i, i, None, gun, r))
    return out


def oku_json(yol, varsayilan=None):
    try:
        return json.loads(Path(yol).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return varsayilan


def beklenen_govde(taban_doc, uretilen_durum):
    """Eski hattın (tools/gunluk.py birlestir) yayınlayacağı gövde — karşılaştırma için."""
    if not isinstance(taban_doc, dict) or not all(k in taban_doc for k in GOVDE):
        return {}
    doc = json.loads(json.dumps(taban_doc))
    for plaka, v in (uretilen_durum or {}).get('iller', {}).items():
        if plaka in doc['dailyCity'] and len(v.get('seviyeler', [])) == 3:
            doc['dailyCity'][plaka] = v['seviyeler']
    return {k: doc[k] for k in doc if k not in ('format', 'version', 'hash')}


def govde_ozeti(govde):
    import hashlib
    return hashlib.sha256(json.dumps(govde, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()[:12]
