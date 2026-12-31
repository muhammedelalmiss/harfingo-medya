"""Ödül kodları ve arkadaş davet sistemi (sunucu tarafı; kurallar burada, uygulama yalnızca sonucu gösterir).

Ödül kodu  : Bot /kod ile üretilir (ör. ILKBILEN-7K2Q). Her oyuncu bir kodu bir kez kullanır; adet ve bitiş sınırı olabilir.
Davet kodu : Her oyuncunun kalıcı 6 haneli kodu (ör. HRF4KQ). Arkadaşı bu kodu girince:
             - arkadaş hemen DAVETLI_ALTIN alır (bir hesap yalnızca bir kez davet kodu kullanabilir,
               yalnızca ilk 30 seviyede, kendi kodunu kullanamaz),
             - davet eden, arkadaşı DAVET_SEVIYE. seviyeye ulaşınca DAVETCI_ALTIN kazanır (en fazla 10 arkadaş için);
               3., 5. ve 10. arkadaşta ayrıca merdiven ödülü (MERDIVEN);
               ödül oyunu bir sonraki açışında hesabına eklenir.
Seviye bilgisi oyunun gönderdiği nabızdan (oyuncu_durum.db) okunur.
"""
import random
import sqlite3
import time
from pathlib import Path

DAVETLI_ALTIN = 150
DAVETCI_ALTIN = 300
DAVETCI_SINIR = 10
DAVET_SEVIYE = 3          # arkadaş bu seviyeye gelince davet edene ödül
MERDIVEN = ((3, 300), (5, 600), (10, 1500))   # oynayan arkadaş sayısı → davet edene tek seferlik ek ödül
DAVETLI_EN_FAZLA_SEVIYE = 30
# Yılbaşı daveti: bu aralıkta (unix, TR 31.12.2026 19:00 - 01.01.2027 24:00) kod girilen davetlerde iki tarafın ödülü de 2 kat.
KAMPANYA = (1798732800, 1798837200)
KAMPANYA_KAT = 2
HARF = 'ABCDEFGHJKLMNPRSTUVYZ23456789'  # karışan harfler (O/0, I/1) yok


def _kat(zaman) -> int:
    return KAMPANYA_KAT if KAMPANYA[0] <= (zaman or 0) < KAMPANYA[1] else 1


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'odul.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS kod(kod TEXT PRIMARY KEY, altin INT, adet INT, kullanilan INT DEFAULT 0,
                                       bitis TEXT, aciklama TEXT, olusturma REAL);
        CREATE TABLE IF NOT EXISTS kod_kullanim(kod TEXT, uid TEXT, zaman REAL, PRIMARY KEY(kod, uid));
        CREATE TABLE IF NOT EXISTS davet_kodu(uid TEXT PRIMARY KEY, kod TEXT UNIQUE, olusturma REAL);
        CREATE TABLE IF NOT EXISTS davet(davetli TEXT PRIMARY KEY, davetci TEXT, zaman REAL,
                                         odul_hak REAL, odul_alindi REAL);
    ''')
    return c


def _seviye(dizin: Path, uid: str) -> int:
    try:
        c = sqlite3.connect(f'file:{dizin / "oyuncu_durum.db"}?mode=ro', uri=True, timeout=5)
        r = c.execute('SELECT seviye FROM durum WHERE uid = ?', (uid,)).fetchone(); c.close()
        return int(r[0] or 0) if r else 0
    except sqlite3.Error:
        return 0


def _ad(dizin: Path, uid: str) -> str:
    try:
        c = sqlite3.connect(f'file:{dizin / "oyuncu_durum.db"}?mode=ro', uri=True, timeout=5)
        r = c.execute('SELECT ad FROM durum WHERE uid = ?', (uid,)).fetchone(); c.close()
        return (r[0] or '') if r else ''
    except sqlite3.Error:
        return ''


def davet_bilgisi(dizin: Path, uid: str) -> dict:
    """Oyuncunun davet kodu (yoksa üretir), kaç kişiyi getirdiği ve bekleyen ödül."""
    c = _db(dizin)
    try:
        r = c.execute('SELECT kod FROM davet_kodu WHERE uid = ?', (uid,)).fetchone()
        if r:
            kod = r[0]
        else:
            for _ in range(50):
                kod = 'HRF' + ''.join(random.choice(HARF) for _ in range(3))
                try:
                    c.execute('INSERT INTO davet_kodu VALUES(?,?,?)', (uid, kod, time.time())); c.commit(); break
                except sqlite3.IntegrityError:
                    continue
        _haklari_guncelle(c, dizin, uid)
        getirdi = c.execute('SELECT COUNT(*) FROM davet WHERE davetci = ?', (uid,)).fetchone()[0]
        oynayan = c.execute('SELECT COUNT(*) FROM davet WHERE davetci = ? AND odul_hak IS NOT NULL', (uid,)).fetchone()[0]
        bekleyen = sum(_kat(z) for (z,) in c.execute(
            'SELECT zaman FROM davet WHERE davetci = ? AND odul_hak IS NOT NULL AND odul_alindi IS NULL', (uid,)))
        kat = _kat(time.time())
        return {'kod': kod, 'getirdi': getirdi, 'oynayan': oynayan, 'bekleyen_altin': bekleyen * DAVETCI_ALTIN,
                'davetli_altin': DAVETLI_ALTIN * kat, 'davetci_altin': DAVETCI_ALTIN * kat, 'seviye_kosulu': DAVET_SEVIYE,
                'sinir': DAVETCI_SINIR, 'merdiven': [{'esik': e, 'altin': a, 'alindi': oynayan >= e} for e, a in MERDIVEN]}
    finally:
        c.close()


def _haklari_guncelle(c, dizin, davetci):
    """Arkadaşı 5. seviyeye ulaşan davetler için ödül hakkı açar (en fazla DAVETCI_SINIR)."""
    verilen = c.execute('SELECT COUNT(*) FROM davet WHERE davetci = ? AND odul_hak IS NOT NULL', (davetci,)).fetchone()[0]
    for (davetli,) in c.execute('SELECT davetli FROM davet WHERE davetci = ? AND odul_hak IS NULL ORDER BY zaman',
                                (davetci,)).fetchall():
        if verilen >= DAVETCI_SINIR:
            break
        if _seviye(dizin, davetli) >= DAVET_SEVIYE:
            c.execute('UPDATE davet SET odul_hak = ? WHERE davetli = ?', (time.time(), davetli)); verilen += 1
    c.commit()


def odul_al(dizin: Path, uid: str) -> dict:
    """Davet edenin bekleyen ödüllerini verir (bir kez). {'altin': n, 'adlar': [...]}"""
    c = _db(dizin)
    try:
        _haklari_guncelle(c, dizin, uid)
        rows = c.execute('SELECT davetli, zaman FROM davet WHERE davetci = ? AND odul_hak IS NOT NULL AND odul_alindi IS NULL',
                         (uid,)).fetchall()
        if not rows:
            return {'altin': 0, 'adlar': []}
        once = c.execute('SELECT COUNT(*) FROM davet WHERE davetci = ? AND odul_alindi IS NOT NULL', (uid,)).fetchone()[0]
        c.executemany('UPDATE davet SET odul_alindi = ? WHERE davetli = ?', [(time.time(), r[0]) for r in rows]); c.commit()
        sonra = once + len(rows)
        bonus = sum(a for e, a in MERDIVEN if once < e <= sonra)   # davet merdiveni: 3., 5. ve 10. arkadaşta ek ödül
        return {'altin': sum(_kat(r[1]) for r in rows) * DAVETCI_ALTIN + bonus, 'merdiven_bonus': bonus, 'adlar': [_ad(dizin, r[0]) for r in rows][:5]}
    finally:
        c.close()


def kod_kullan(dizin: Path, uid: str, kod: str, seviye: int) -> dict:
    """Ödül ya da davet kodu. Dönüş: {'ok': bool, 'altin': n, 'tur': 'odul'|'davet', 'mesaj': str, 'davetci': ad}"""
    kod = (kod or '').translate(str.maketrans('çğıöşüÇĞİÖŞÜ', 'CGIOSUCGIOSU')).upper()  # "teşekkür" da kabul
    kod = ''.join(ch for ch in kod if (ch.isascii() and ch.isalnum()) or ch == '-')[:24]
    if len(kod) < 4:
        return {'ok': False, 'mesaj': 'Kod geçersiz.'}
    c = _db(dizin)
    try:
        # 1) davet kodu
        r = c.execute('SELECT uid FROM davet_kodu WHERE kod = ?', (kod,)).fetchone()
        if r:
            davetci = r[0]
            if davetci == uid:
                return {'ok': False, 'mesaj': 'Kendi davet kodunu kullanamazsın 🙂 Arkadaşlarına gönder!'}
            if c.execute('SELECT 1 FROM davet WHERE davetli = ?', (uid,)).fetchone():
                return {'ok': False, 'mesaj': 'Bir davet kodunu zaten kullandın.'}
            if seviye > DAVETLI_EN_FAZLA_SEVIYE:
                return {'ok': False, 'mesaj': f'Davet kodları oyuna yeni başlayanlar için (ilk {DAVETLI_EN_FAZLA_SEVIYE} bölüm).'}
            if c.execute('SELECT 1 FROM davet WHERE davetli = ? AND davetci = ?', (davetci, uid)).fetchone():
                return {'ok': False, 'mesaj': 'Seni davet eden kişinin kodunu kullanamazsın.'}
            simdi = time.time(); hediye = DAVETLI_ALTIN * _kat(simdi)
            c.execute('INSERT INTO davet VALUES(?,?,?,NULL,NULL)', (uid, davetci, simdi)); c.commit()
            return {'ok': True, 'tur': 'davet', 'altin': hediye, 'davetci': _ad(dizin, davetci),
                    'mesaj': f'Hoş geldin! Davet hediyesi: {hediye} altın 🎁'}
        # 2) ödül kodu
        r = c.execute('SELECT altin, adet, kullanilan, bitis FROM kod WHERE kod = ?', (kod,)).fetchone()
        if not r:
            return {'ok': False, 'mesaj': 'Böyle bir kod bulunamadı. Yazımını kontrol et.'}
        altin, adet, kullanilan, bitis = r
        if bitis and time.strftime('%Y-%m-%d') > bitis:
            return {'ok': False, 'mesaj': 'Bu kodun süresi dolmuş.'}
        if adet and kullanilan >= adet:
            return {'ok': False, 'mesaj': 'Bu kodun kullanım hakkı bitmiş.'}
        try:
            c.execute('INSERT INTO kod_kullanim VALUES(?,?,?)', (kod, uid, time.time()))
        except sqlite3.IntegrityError:
            return {'ok': False, 'mesaj': 'Bu kodu zaten kullandın.'}
        c.execute('UPDATE kod SET kullanilan = kullanilan + 1 WHERE kod = ?', (kod,)); c.commit()
        return {'ok': True, 'tur': 'odul', 'altin': int(altin), 'mesaj': f'Kod kabul edildi: +{altin} altın 🎉'}
    finally:
        c.close()


def kod_uret(dizin: Path, altin: int, adet: int = 1, gun: int = 30, on_ek: str = 'HRF', aciklama: str = '') -> str:
    c = _db(dizin)
    try:
        bitis = time.strftime('%Y-%m-%d', time.localtime(time.time() + gun * 86400)) if gun else ''
        on_ek = ''.join(ch for ch in on_ek.upper() if ch.isalnum())[:10] or 'HRF'
        for _ in range(50):
            kod = f'{on_ek}-' + ''.join(random.choice(HARF) for _ in range(4))
            try:
                c.execute('INSERT INTO kod VALUES(?,?,?,0,?,?,?)', (kod, altin, adet, bitis, aciklama[:100], time.time())); c.commit()
                return kod
            except sqlite3.IntegrityError:
                continue
        raise RuntimeError('kod üretilemedi')
    finally:
        c.close()


def ozet(dizin: Path) -> dict:
    c = _db(dizin)
    try:
        return {
            'davet': c.execute('SELECT COUNT(*) FROM davet').fetchone()[0],
            'davet_oynayan': c.execute('SELECT COUNT(*) FROM davet WHERE odul_hak IS NOT NULL').fetchone()[0],
            'kodlar': [dict(zip(('kod', 'altin', 'adet', 'kullanilan', 'bitis', 'aciklama'), r)) for r in
                       c.execute('SELECT kod, altin, adet, kullanilan, bitis, aciklama FROM kod ORDER BY olusturma DESC LIMIT 15')],
        }
    finally:
        c.close()
