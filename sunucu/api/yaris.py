"""Akşam Yarışı: her akşam 21:00'de herkes aynı bulmacayı çözer; en hızlı bitiren kazanır.

 - Bulmaca gün için sabittir (içerikteki uygun bölümlerden tarihe göre seçilir) ve yalnızca 21:00-21:15 arası verilir.
 - Süre SUNUCU saatiyle ölçülür (bulmaca alındığı an → bitirme bildirimi); her ipucu +15 sn.
 - Bitirme bildiriminde bulunan kelimeler ızgarayla karşılaştırılır; hepsi yoksa sıralamaya girilmez.
 - 21:20'den sonra (harfingo-pushla) sonuç kesinleşir: ilk 3'e 100/60/40, bitiren herkese 15 altın;
   ilk 100 memleketine bonus puan (1. 100, 2. 99 … en az 10) yazar.
"""
import hashlib
import sqlite3
import time
from pathlib import Path

from isim_filtre import temiz_ad

BASLA_SA, BASLA_DK = 21, 0
SURE_DK = 15          # katılım penceresi
TESLIM_DK = 20        # bu dakikaya kadar bitirme kabul edilir (15'te başlayan da bitirebilsin)
IPUCU_SN = 15
ODUL = (100, 60, 40)
BITIREN_ODUL = 15

# Özel günler: o gün normal 21:00 yarışının yerine geçer (saat, ad, ödül, rozet). Uygulama bunları /v1/yaris'ten okur.
OZEL = {
    '2026-12-31': {'sa': 23, 'dk': 0, 'ad': 'Yılbaşı Yarışı', 'odul': (500, 300, 200), 'bitiren': 50, 'rozet': 'yilbasi2027'},
}


def ayar(t=None, gun=None):
    o = OZEL.get(gun or gun_anahtari(t), {})
    return {'sa': o.get('sa', BASLA_SA), 'dk': o.get('dk', BASLA_DK), 'ad': o.get('ad', 'Akşam Yarışı'),
            'odul': tuple(o.get('odul', ODUL)), 'bitiren': o.get('bitiren', BITIREN_ODUL), 'rozet': o.get('rozet')}


def altin(gun, sira):
    a = ayar(gun=gun)
    return a['odul'][sira - 1] if sira <= len(a['odul']) else a['bitiren']


def tr(t=None):
    return time.gmtime((t or time.time()) + 3 * 3600)


def gun_anahtari(t=None):
    return time.strftime('%Y-%m-%d', tr(t))


def _gun_basi(t=None):
    t = t or time.time()
    g = tr(t)
    return t - (g.tm_hour * 3600 + g.tm_min * 60 + g.tm_sec)


def pencere(t=None):
    """(başlangıç, kapanış, teslim sonu) unix zamanları — bugünün yarışı."""
    a = ayar(t)
    b = _gun_basi(t) + a['sa'] * 3600 + a['dk'] * 60
    return b, b + SURE_DK * 60, b + TESLIM_DK * 60


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'yaris.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS katilim(gun TEXT, uid TEXT, ad TEXT, il INT, basla REAL, bitis REAL, ipucu INT, sure REAL,
                                           PRIMARY KEY(gun, uid));
        CREATE TABLE IF NOT EXISTS bitti(gun TEXT PRIMARY KEY, zaman REAL);
    ''')
    return c


_YAYGIN = None


def _yaygin():
    global _YAYGIN
    if _YAYGIN is None:
        import re
        try:
            _YAYGIN = set(re.findall(r'[A-ZÇĞİÖŞÜ]+', (Path(__file__).resolve().parent / 'yaygin.txt').read_text(encoding='utf-8').upper()))
        except OSError:
            _YAYGIN = set()
    return _YAYGIN


def bulmaca(doc, gun):
    """Günün bulmacası: 7-8 harfli çark, 6-8 kelime, en az 2 kelime 6+ harf, ızgara ≤ 11x11 (normal bölümlerden zor).
    Tarihe göre sabit seçilir, çark harfleri her gün farklı karıştırılır. (16.12.2026: kullanıcı isteğiyle zorlaştırıldı)"""
    hepsi = [L for p in sorted(doc['levelTiers'], key=int) for t in doc['levelTiers'][p][1:] for L in t
             if 7 <= len(L[0]) <= 8 and 6 <= len(L[3]) <= 8 and L[1] <= 11 and L[2] <= 11
             and sum(1 for g in L[3] if len(g[0]) >= 6) >= 2 and all(len(g[0]) >= 4 for g in L[3])]
    if not hepsi:   # yedek: eski ölçüt
        hepsi = [L for p in doc['levelTiers'] for t in doc['levelTiers'][p] for L in t
                 if 6 <= len(L[0]) <= 7 and 5 <= len(L[3]) <= 7 and all(len(g[0]) >= 4 for g in L[3])]
    if not hepsi:
        return None
    aday = sorted(hepsi, key=lambda L: L[-1] if isinstance(L[-1], str) else str(L[-1]))
    h = int(hashlib.sha256(('harfingo-yaris-' + gun).encode()).hexdigest(), 16)
    L = aday[h % len(aday)]
    harf = list(L[0])
    import random
    random.Random(h).shuffle(harf)
    return [''.join(harf), L[1], L[2], L[3], L[4], '']


def durum(dizin: Path, t=None):
    t = t or time.time()
    b, k, s = pencere(t)
    gun = gun_anahtari(t)
    c = _db(dizin)
    try:
        katilan = c.execute('SELECT COUNT(*) FROM katilim WHERE gun = ?', (gun,)).fetchone()[0]
        ilk = c.execute('SELECT ad, il, sure FROM katilim WHERE gun = ? AND sure IS NOT NULL ORDER BY sure LIMIT 3', (gun,)).fetchall()
        biten = c.execute('SELECT COUNT(*) FROM katilim WHERE gun = ? AND sure IS NOT NULL', (gun,)).fetchone()[0]
    finally:
        c.close()
    a = ayar(t)
    asama = 'bekliyor' if t < b else ('acik' if t < k else ('sonuclaniyor' if t < s else 'bitti'))
    return {'asama': asama, 'baslangic_kalan_sn': max(0, int(b - t)), 'kapanis_kalan_sn': max(0, int(k - t)),
            'katilan': katilan, 'biten': biten, 'ilk3': [{'ad': temiz_ad(a or 'Oyuncu'), 'il': il, 'sure': round(su, 1)} for a, il, su in ilk],
            'odul': a['odul'], 'bitiren_odul': a['bitiren'], 'saat': f"{a['sa']:02d}:{a['dk']:02d}", 'ad': a['ad'],
            **({'rozet': a['rozet']} if a['rozet'] else {})}


def baslat(dizin: Path, doc, uid, ad, il, t=None):
    """Bulmacayı verir ve (ilk kez) başlangıç saatini yazar. Pencere dışında None."""
    t = t or time.time()
    b, k, _ = pencere(t)
    if not (b <= t < k):
        return None
    gun = gun_anahtari(t)
    c = _db(dizin)
    try:
        c.execute('INSERT OR IGNORE INTO katilim VALUES(?,?,?,?,?,NULL,0,NULL)', (gun, uid, temiz_ad((ad or '')[:16]), il or 0, t)); c.commit()
        basla = c.execute('SELECT basla FROM katilim WHERE gun = ? AND uid = ?', (gun, uid)).fetchone()[0]
    finally:
        c.close()
    return {'bulmaca': bulmaca(doc, gun), 'gecen_sn': round(t - basla, 1), 'kapanis_kalan_sn': int(k - t)}


def bitir(dizin: Path, doc, uid, kelimeler, ipucu, t=None):
    t = t or time.time()
    _, _, s = pencere(t)
    gun = gun_anahtari(t)
    if t > s:
        return {'ok': False, 'mesaj': 'Yarış sona erdi.'}
    L = bulmaca(doc, gun)
    gerek = {g[0] for g in L[3]} if L else set()
    if not gerek or not gerek.issubset({str(k).upper() for k in (kelimeler or [])}):
        return {'ok': False, 'mesaj': 'Bulmacanın tüm kelimeleri bulunmadan yarış tamamlanmaz.'}
    c = _db(dizin)
    try:
        r = c.execute('SELECT basla, sure FROM katilim WHERE gun = ? AND uid = ?', (gun, uid)).fetchone()
        if not r:
            return {'ok': False, 'mesaj': 'Bu akşamki yarışa katılım kaydın bulunamadı.'}
        if r[1] is None:
            ip = max(0, min(int(ipucu or 0), 50))
            sure = (t - r[0]) + ip * IPUCU_SN
            c.execute('UPDATE katilim SET bitis = ?, ipucu = ?, sure = ? WHERE gun = ? AND uid = ?', (t, ip, sure, gun, uid)); c.commit()
        sure = c.execute('SELECT sure FROM katilim WHERE gun = ? AND uid = ?', (gun, uid)).fetchone()[0]
        sira = c.execute('SELECT COUNT(*) FROM katilim WHERE gun = ? AND sure IS NOT NULL AND sure < ?', (gun, sure)).fetchone()[0] + 1
        biten = c.execute('SELECT COUNT(*) FROM katilim WHERE gun = ? AND sure IS NOT NULL', (gun,)).fetchone()[0]
        rz = ayar(gun=gun)['rozet']
        return {'ok': True, 'sure': round(sure, 1), 'sira': sira, 'biten': biten, **({'rozet': rz} if rz else {})}
    finally:
        c.close()


def sonuclandir(dizin: Path, gun):
    """Günün yarışını kesinleştirir (bir kez): sıralama listesi [(uid, ad, il, sure, sira)] döner; zaten yapıldıysa None."""
    c = _db(dizin)
    try:
        if c.execute('SELECT 1 FROM bitti WHERE gun = ?', (gun,)).fetchone():
            return None
        r = c.execute('SELECT uid, ad, il, sure FROM katilim WHERE gun = ? AND sure IS NOT NULL ORDER BY sure', (gun,)).fetchall()
        c.execute('INSERT INTO bitti VALUES(?,?)', (gun, time.time())); c.commit()
        return [(u, a, il, su, i + 1) for i, (u, a, il, su) in enumerate(r)]
    finally:
        c.close()
