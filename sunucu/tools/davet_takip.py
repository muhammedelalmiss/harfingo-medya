"""Davet takibi: /davet ile davet edilen kişi ~1 gün içinde "Test kullanıcısı ol" adımına gelmediyse
Telegram'a ona özel, iletilmeye hazır bir hatırlatma mesajı hazırlar (her davet için en fazla bir kez).

Kayıtlar: /var/lib/harfingo-bot/davetler.json  {kod: {ad, zaman, hatirlatma?, tamam?}}  (bot /davet'te yazar)
Huni:     /var/lib/harfingo/huni.db  huni(gun, adim, davet, sayi)  (test sayfası ve /git düğmeleri yazar)
"""
import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

TR = timezone(timedelta(hours=3))
KAYIT = Path('/var/lib/harfingo-bot/davetler.json')
HUNI = Path('/var/lib/harfingo/huni.db')
TEST_LINK = 'https://49-12-226-254.sslip.io/test'
BEKLE_SAAT = 20       # davetten sonra bu kadar saat geçmeden hatırlatma yok
EN_FAZLA_GUN = 10     # bundan eski davetler için hatırlatma yok


def oku():
    try:
        return json.loads(KAYIT.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def yaz(d):
    KAYIT.parent.mkdir(parents=True, exist_ok=True)
    tmp = KAYIT.with_suffix('.tmp')
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(tmp, KAYIT)


def kaydet(kod, ad):
    """Bot /davet çağırınca: davet kodunu ve adı kaydeder (aynı kod yeniden davet edilirse süre baştan başlar)."""
    if not kod:
        return
    d = oku()
    d[kod] = {'ad': ad or kod, 'zaman': datetime.now(TR).isoformat(timespec='seconds')}
    yaz(d)


def huni_adimlari():
    """{kod: {'adimlar': {adim: sayi}, 'ilk': 'YYYY-MM-DD'}} (son 30 gün)."""
    if not HUNI.exists():
        return {}
    c = sqlite3.connect(f'file:{HUNI}?mode=ro', uri=True, timeout=5)
    try:
        r = c.execute("SELECT davet, adim, SUM(sayi), MIN(gun) FROM huni WHERE davet != '-' "
                      "AND gun >= date('now', '+3 hours', '-30 days') GROUP BY davet, adim").fetchall()
    finally:
        c.close()
    out = {}
    for kod, adim, n, ilk in r:
        k = out.setdefault(kod, {'adimlar': {}, 'ilk': ilk})
        k['adimlar'][adim] = n
        k['ilk'] = min(k['ilk'], ilk)
    return out


def mesaj(ad, kod, durum):
    selam = f'Selam {ad}! ' if ad and ad != kod else 'Selam! '
    link = f'{TEST_LINK}?d={kod}'
    if durum == 'acmadi':
        return (f'{selam}Harfingo testine bakabildin mi? 🧩 1 dakika sürüyor:\n\n'
                f'1) {link}\n2) "Gruba katıl" → 2-3 dk bekle → "Test kullanıcısı ol" → Google Play\'den indir.\n\n'
                'Kapalı testi geçmemiz için senin desteğin çok önemli 🙏')
    if durum == 'grupta':
        return (f'{selam}Gruba katılmışsın, teşekkürler 🙌 Son bir adım kaldı: aynı sayfada "Test kullanıcısı ol"a bas, '
                f'sonra Google Play\'den Harfingo\'yu indir:\n\n{link}\n\n'
                '"Uygulama bulunamadı" derse Play Store\'daki Google hesabının gruba katıldığın hesapla aynı olduğundan emin ol.')
    return (f'{selam}Sayfayı açmışsın ama kurulum yarım kalmış gibi 🙂 Sırasıyla:\n\n'
            f'1) {link}\n2) "Gruba katıl" → 2-3 dk bekle → "Test kullanıcısı ol" → Google Play\'den indir.\n\n'
            'Takıldığın yer olursa yaz, hemen yardım edeyim!')


def kontrol(simdi=None, kayitli_yaz=True):
    """Hatırlatılacak davetler: [(ad, kod, durum, mesaj)]. Hatırlatılanlar işaretlenir (bir daha gönderilmez)."""
    simdi = simdi or datetime.now(TR)
    d = oku()
    huni = huni_adimlari()
    cikti, degisti = [], False
    # /davet kaydı olmayan ama sayfayı açmış eski kodlar da takip edilir (ilk görüldüğü gün baz alınır)
    for kod, h in huni.items():
        if kod not in d and h['adimlar'].get('sayfa'):
            d[kod] = {'ad': kod, 'zaman': datetime.fromisoformat(h['ilk'] + 'T12:00:00+03:00').isoformat(), 'kayitsiz': True}
            degisti = True
    for kod, k in d.items():
        if k.get('tamam') or k.get('hatirlatma'):
            continue
        adim = huni.get(kod, {}).get('adimlar', {})
        if adim.get('test') or adim.get('indir'):
            k['tamam'] = simdi.isoformat(timespec='seconds'); degisti = True
            continue
        try:
            z = datetime.fromisoformat(k['zaman'])
        except (KeyError, ValueError):
            continue
        yas = simdi - z
        if yas < timedelta(hours=BEKLE_SAAT) or yas > timedelta(days=EN_FAZLA_GUN):
            continue
        durum = 'grupta' if adim.get('grup') else ('acti' if adim.get('sayfa') else 'acmadi')
        cikti.append((k.get('ad', kod), kod, durum, mesaj(k.get('ad', kod), kod, durum)))
        k['hatirlatma'] = simdi.isoformat(timespec='seconds'); degisti = True
    if degisti and kayitli_yaz:
        yaz(d)
    return cikti


def ozet():
    """/huni için davet bazında kısa durum listesi."""
    d, huni = oku(), huni_adimlari()
    s = []
    for kod, k in sorted(d.items(), key=lambda x: x[1].get('zaman', ''), reverse=True)[:20]:
        a = huni.get(kod, {}).get('adimlar', {})
        if a.get('test') or a.get('indir') or k.get('tamam'):
            e = '✅ test kullanıcısı oldu'
        elif a.get('grup'):
            e = '🟡 gruba katıldı, test adımı eksik'
        elif a.get('sayfa'):
            e = '🟠 sayfayı açtı'
        else:
            e = '⚪ henüz açmadı'
        s.append(f'• {k.get("ad", kod)}: {e}' + (' · hatırlatıldı' if k.get('hatirlatma') else ''))
    return s
