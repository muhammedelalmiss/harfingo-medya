"""Memleketin için oyna: illerin günlük ve haftalık puan yarışı.

Oyuncunun kazandığı puan (oyunun nabzındaki toplam puanın gün/hafta içindeki artışı) memleketine yazılır.
 - Yalnızca Firebase kimliği doğrulanmış nabızlar sayılır (sahte uid ile puan şişirilemez).
 - Oyuncu başına günlük en fazla GUNLUK_UST, haftalık en fazla HAFTALIK_UST puan sayılır.
 - Oyuncunun o gün/hafta hangi ile yazdığı ilk nabızda sabitlenir (gün ortasında il değiştirip iki ile puan yazılamaz).
Gece 00:05'ten sonra dünün ilk 3 iline katkı veren oyunculara altın (harfingo-pushla); pazartesi haftalık ödül.
"""
import json
import sqlite3
import time
from pathlib import Path

GUNLUK_UST = 2500
HAFTALIK_UST = 12000
KATKI_ESIK = 30                      # ödül için en az bu kadar katkı
GUN_ODUL = (50, 30, 20)              # günün 1., 2., 3. ili
HAFTA_ODUL = (300, 200, 100)         # Memleket Savaşı: haftanın 1., 2., 3. ili
ILLER = json.load(open(Path(__file__).resolve().parent.parent / 'tools' / 'iller.json', encoding='utf-8'))


def tr_zaman(t=None):
    return time.gmtime((t or time.time()) + 3 * 3600)


def gun_anahtari(t=None):
    return time.strftime('%Y-%m-%d', tr_zaman(t))


def hafta_anahtari(t=None):
    t = t or time.time()
    g = tr_zaman(t)
    return time.strftime('%Y-%m-%d', tr_zaman(t - g.tm_wday * 86400))   # pazartesi


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'memleket.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS gun(anahtar TEXT, uid TEXT, il INT, ilk INT, son INT, PRIMARY KEY(anahtar, uid));
        CREATE TABLE IF NOT EXISTS hafta(anahtar TEXT, uid TEXT, il INT, ilk INT, son INT, PRIMARY KEY(anahtar, uid));
        CREATE TABLE IF NOT EXISTS odul(uid TEXT, anahtar TEXT, tur TEXT, sira INT, il INT, altin INT, alindi REAL,
                                        PRIMARY KEY(uid, anahtar, tur));
        CREATE TABLE IF NOT EXISTS bitti(anahtar TEXT PRIMARY KEY, zaman REAL);
        CREATE TABLE IF NOT EXISTS ek(gun TEXT, hafta TEXT, uid TEXT, il INT, puan INT, kaynak TEXT, PRIMARY KEY(gun, uid, kaynak));
    ''')
    return c


def kaydet(dizin: Path, uid: str, il: int, puan: int, t=None):
    if not il or str(il) not in ILLER or puan is None or puan < 0:
        return
    c = _db(dizin)
    try:
        for tablo, anahtar in (('gun', gun_anahtari(t)), ('hafta', hafta_anahtari(t))):
            c.execute(f'INSERT OR IGNORE INTO {tablo} VALUES(?,?,?,?,?)', (anahtar, uid, il, puan, puan))
            c.execute(f'UPDATE {tablo} SET son = MAX(son, ?) WHERE anahtar = ? AND uid = ?', (puan, anahtar, uid))
        c.commit()
    finally:
        c.close()


def siralama(dizin: Path, tablo: str, anahtar: str):
    ust = GUNLUK_UST if tablo == 'gun' else HAFTALIK_UST
    c = _db(dizin)
    try:
        r = c.execute(f'''SELECT il, SUM(MIN(MAX(son - ilk, 0), ?)), SUM(son > ilk) FROM {tablo}
                          WHERE anahtar = ? AND il > 0 GROUP BY il''', (ust, anahtar)).fetchall()
    finally:
        c.close()
    iller = {il: {'plaka': il, 'il': ILLER.get(str(il), '?'), 'puan': int(p or 0), 'oyuncu': int(n or 0)} for il, p, n in r}
    c = _db(dizin)
    try:   # Akşam Yarışı gibi kaynaklardan gelen bonus puanlar
        for il, p in c.execute(f'SELECT il, SUM(puan) FROM ek WHERE {"gun" if tablo == "gun" else "hafta"} = ? AND il > 0 GROUP BY il', (anahtar,)):
            x = iller.setdefault(il, {'plaka': il, 'il': ILLER.get(str(il), '?'), 'puan': 0, 'oyuncu': 0})
            x['puan'] += int(p or 0)
    finally:
        c.close()
    liste = [x for x in iller.values() if x['puan'] > 0]
    return sorted(liste, key=lambda x: (-x['puan'], -x['oyuncu'], x['plaka']))


def _ozet(liste, il):
    s = {'ilk10': liste[:10], 'toplam_il': len(liste)}
    for i, x in enumerate(liste):
        if x['plaka'] == il:
            s.update(sira=i + 1, puan=x['puan'], oyuncu=x['oyuncu'])
            if i > 0:
                s['onundeki'] = {'il': liste[i - 1]['il'], 'fark': liste[i - 1]['puan'] - x['puan'] + 1}
            if i + 1 < len(liste):
                s['arkasindaki'] = {'il': liste[i + 1]['il'], 'fark': x['puan'] - liste[i + 1]['puan']}
            break
    return s


def durum(dizin: Path, il: int):
    t = time.time(); g = tr_zaman(t)
    gece = 86400 - (g.tm_hour * 3600 + g.tm_min * 60 + g.tm_sec)
    dun = gun_anahtari(t - 86400)
    hafta = siralama(dizin, 'hafta', hafta_anahtari(t))
    gecen = siralama(dizin, 'hafta', hafta_anahtari(t - 7 * 86400))[:3]
    return {
        'il': il, 'il_adi': ILLER.get(str(il), ''),
        'gun': _ozet(siralama(dizin, 'gun', gun_anahtari(t)), il),
        'hafta': _ozet(hafta, il),
        # Memleket Savaşı: geçen haftanın şampiyonu ve ilk 3'ü, bu haftanın tüm illeri (harita/sıralama için)
        'sampiyon': gecen[0] if gecen else None,
        'gecen_hafta': gecen,
        'savas': [[x['plaka'], x['puan']] for x in hafta],
        'dun': siralama(dizin, 'gun', dun)[:3],
        'gun_kalan_sn': gece,
        'hafta_kalan_sn': gece + (6 - g.tm_wday) * 86400,
        'odul': {'gun': GUN_ODUL, 'hafta': HAFTA_ODUL},
    }


def donem_sonu(dizin: Path, tablo: str, anahtar: str):
    """Biten gün/haftanın ilk 3 iline katkı verenlere ödül yazar (bir kez). Özet döner; zaten yapıldıysa None."""
    c = _db(dizin)
    try:
        if c.execute('SELECT 1 FROM bitti WHERE anahtar = ?', (f'{tablo}:{anahtar}',)).fetchone():
            return None
        ust = GUNLUK_UST if tablo == 'gun' else HAFTALIK_UST
        odul = GUN_ODUL if tablo == 'gun' else HAFTA_ODUL
        liste = siralama(dizin, tablo, anahtar)
        ozet = []
        for sira, x in enumerate(liste[:3]):
            uids = [u for (u,) in c.execute(f'SELECT uid FROM {tablo} WHERE anahtar = ? AND il = ? AND MIN(son - ilk, ?) >= ?',
                                           (anahtar, x['plaka'], ust, KATKI_ESIK))]
            for u in uids:
                c.execute('INSERT OR IGNORE INTO odul VALUES(?,?,?,?,?,?,NULL)', (u, anahtar, tablo, sira + 1, x['plaka'], odul[sira]))
            ozet.append({**x, 'sira': sira + 1, 'odullu': len(uids), 'altin': odul[sira]})
        c.execute('INSERT INTO bitti VALUES(?,?)', (f'{tablo}:{anahtar}', time.time()))
        c.commit()
        return ozet
    finally:
        c.close()


def odul_al(dizin: Path, uid: str):
    c = _db(dizin)
    try:
        rows = c.execute('SELECT anahtar, tur, sira, il, altin FROM odul WHERE uid = ? AND alindi IS NULL', (uid,)).fetchall()
        if rows:
            c.execute('UPDATE odul SET alindi = ? WHERE uid = ? AND alindi IS NULL', (time.time(), uid)); c.commit()
        return [{'anahtar': a, 'tur': t, 'sira': s, 'il': ILLER.get(str(il), ''), 'altin': al} for a, t, s, il, al in rows]
    finally:
        c.close()


def ek_ekle(dizin: Path, uid: str, il: int, puan: int, kaynak: str, t=None):
    """Bonus puanı oyuncunun memleketine yazar (ör. Akşam Yarışı ilk 100). Aynı gün/kaynak için bir kez."""
    if not il or str(il) not in ILLER or puan <= 0:
        return
    c = _db(dizin)
    try:
        c.execute('INSERT OR IGNORE INTO ek VALUES(?,?,?,?,?,?)', (gun_anahtari(t), hafta_anahtari(t), uid, il, int(puan), kaynak)); c.commit()
    finally:
        c.close()


def odul_yaz(dizin: Path, uid: str, anahtar: str, tur: str, sira: int, il: int, altin: int):
    """Oyuncuya bekleyen altın ödülü yazar (oyun açılınca /v1/odul/al?memleket=1 ile alınır)."""
    c = _db(dizin)
    try:
        c.execute('INSERT OR IGNORE INTO odul VALUES(?,?,?,?,?,?,NULL)', (uid, anahtar, tur, sira, il or 0, int(altin))); c.commit()
    finally:
        c.close()
