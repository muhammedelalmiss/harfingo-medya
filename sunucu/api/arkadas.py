"""Arkadaşlar: davet koduyla arkadaş ekleme (karşılıklı), liste, günlük hediye, meydan okuma.

 - Kimlik: oyuncunun davet kodu (HRFxxx, odul.db davet_kodu) aynı zamanda arkadaş kodudur.
 - Kişisel bildirim: oyuncu 'k_<KOD>' FCM konusuna abone olur; API bildirimi kuyruğa yazar
   (/var/lib/harfingo/kisisel-push.jsonl), harfingo-pushla 5 dakikada bir gönderir.
 - Hediye: her arkadaşa günde 1 hediye (alan 25 altın); günde en çok 5 hediye alınabilir.
"""
import json
import sqlite3
import time
from pathlib import Path

EN_FAZLA = 50
HEDIYE_ALTIN = 25
GUNLUK_HEDIYE_SINIRI = 5
KUYRUK = 'kisisel-push.jsonl'


def _gun(t=None):
    return time.strftime('%Y-%m-%d', time.gmtime((t or time.time()) + 3 * 3600))


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'arkadas.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS arkadas(a TEXT, b TEXT, zaman REAL, PRIMARY KEY(a, b));
        CREATE TABLE IF NOT EXISTS hediye(gonderen TEXT, alan TEXT, gun TEXT, alindi REAL, PRIMARY KEY(gonderen, alan, gun));
        CREATE TABLE IF NOT EXISTS meydan(gonderen TEXT, alan TEXT, kod TEXT, mod TEXT, zaman REAL, PRIMARY KEY(gonderen, alan));
    ''')
    return c


def _kod_uid(dizin: Path, kod: str):
    c = sqlite3.connect(dizin / 'odul.db', timeout=10)
    try:
        r = c.execute('SELECT uid FROM davet_kodu WHERE kod = ?', (kod.strip().upper(),)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None
    finally:
        c.close()


def _uid_kod(dizin: Path, uids):
    if not uids:
        return {}
    c = sqlite3.connect(dizin / 'odul.db', timeout=10)
    try:
        q = ','.join('?' * len(uids))
        return dict(c.execute(f'SELECT uid, kod FROM davet_kodu WHERE uid IN ({q})', list(uids)).fetchall())
    except sqlite3.Error:
        return {}
    finally:
        c.close()


def _profiller(dizin: Path, uids):
    if not uids:
        return {}
    try:
        c = sqlite3.connect(f'file:{dizin / "oyuncu_durum.db"}?mode=ro', uri=True, timeout=5)
        q = ','.join('?' * len(uids))
        r = c.execute(f'SELECT uid, ad, il, seviye, puan, son FROM durum WHERE uid IN ({q})', list(uids)).fetchall()
        c.close()
        return {x[0]: {'ad': x[1] or 'Oyuncu', 'il': x[2] or 0, 'seviye': x[3] or 0, 'puan': x[4] or 0, 'son': x[5] or 0} for x in r}
    except sqlite3.Error:
        return {}


def bildir(dizin: Path, uid: str, baslik: str, metin: str, veri=None):
    k = _uid_kod(dizin, [uid]).get(uid)
    if not k:
        return
    with open(dizin / KUYRUK, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'konu': f'k_{k}', 'baslik': baslik[:65], 'metin': metin[:200], 'zaman': time.time()},
                           ensure_ascii=False) + '\n')


def _ad(dizin, uid):
    return _profiller(dizin, [uid]).get(uid, {}).get('ad') or 'Bir arkadaşın'


def ekle(dizin: Path, uid: str, kod: str):
    hedef = _kod_uid(dizin, kod or '')
    if not hedef:
        return {'ok': False, 'mesaj': 'Bu kodla bir oyuncu bulunamadı.'}
    if hedef == uid:
        return {'ok': False, 'mesaj': 'Kendi kodunu ekleyemezsin 🙂'}
    c = _db(dizin)
    try:
        if c.execute('SELECT 1 FROM arkadas WHERE a = ? AND b = ?', (uid, hedef)).fetchone():
            return {'ok': False, 'mesaj': 'Zaten arkadaşsınız.'}
        if c.execute('SELECT count(*) FROM arkadas WHERE a = ?', (uid,)).fetchone()[0] >= EN_FAZLA:
            return {'ok': False, 'mesaj': f'En çok {EN_FAZLA} arkadaş ekleyebilirsin.'}
        t = time.time()
        c.execute('INSERT OR IGNORE INTO arkadas VALUES(?,?,?)', (uid, hedef, t))
        c.execute('INSERT OR IGNORE INTO arkadas VALUES(?,?,?)', (hedef, uid, t))
        c.commit()
    finally:
        c.close()
    bildir(dizin, hedef, '👥 Yeni arkadaş!', f'{_ad(dizin, uid)} seni Harfingo\'da arkadaş ekledi. Hadi bir düello at!')
    return {'ok': True, 'ad': _ad(dizin, hedef)}


def sil(dizin: Path, uid: str, kod: str):
    hedef = _kod_uid(dizin, kod or '')
    if not hedef:
        return {'ok': False}
    c = _db(dizin)
    try:
        c.execute('DELETE FROM arkadas WHERE (a = ? AND b = ?) OR (a = ? AND b = ?)', (uid, hedef, hedef, uid))
        c.commit()
    finally:
        c.close()
    return {'ok': True}


def liste(dizin: Path, uid: str):
    c = _db(dizin)
    gun = _gun()
    try:
        uids = [r[0] for r in c.execute('SELECT b FROM arkadas WHERE a = ? ORDER BY zaman', (uid,))]
        gonderilen = {r[0] for r in c.execute('SELECT alan FROM hediye WHERE gonderen = ? AND gun = ?', (uid, gun))}
        bekleyen = c.execute('SELECT gonderen FROM hediye WHERE alan = ? AND alindi IS NULL', (uid,)).fetchall()
        meydan = c.execute('SELECT gonderen, kod, mod, zaman FROM meydan WHERE alan = ? AND zaman > ?',
                           (uid, time.time() - 3 * 86400)).fetchall()
        alinan_bugun = c.execute('SELECT count(*) FROM hediye WHERE alan = ? AND alindi IS NOT NULL AND date(alindi + 10800, "unixepoch") = ?',
                                 (uid, gun)).fetchone()[0]
    finally:
        c.close()
    tum = set(uids) | {b[0] for b in bekleyen} | {m[0] for m in meydan} | {uid}
    prof, kodlar = _profiller(dizin, tum), _uid_kod(dizin, tum)
    simdi = time.time()

    def kart(u):
        p = prof.get(u, {'ad': 'Oyuncu', 'il': 0, 'seviye': 0, 'puan': 0, 'son': 0})
        return {**p, 'kod': kodlar.get(u, ''), 'aktif_dk': int((simdi - p['son']) / 60) if p['son'] else None}

    arkadaslar = [{**kart(u), 'hediye_gonderildi': u in gonderilen} for u in uids]
    return {
        'ok': True, 'ben': kart(uid), 'arkadaslar': arkadaslar,
        'hediye_bekleyen': len(bekleyen), 'hediye_alinabilir': max(0, min(len(bekleyen), GUNLUK_HEDIYE_SINIRI - alinan_bugun)),
        'hediye_altin': HEDIYE_ALTIN,
        'meydan': [{'ad': kart(m[0])['ad'], 'kod_oyuncu': kart(m[0])['kod'], 'duello': m[1], 'mod': m[2], 'zaman': m[3]} for m in meydan],
    }


def hediye_gonder(dizin: Path, uid: str, kod: str):
    hedef = _kod_uid(dizin, kod or '')
    if not hedef:
        return {'ok': False, 'mesaj': 'Oyuncu bulunamadı.'}
    c = _db(dizin)
    try:
        if not c.execute('SELECT 1 FROM arkadas WHERE a = ? AND b = ?', (uid, hedef)).fetchone():
            return {'ok': False, 'mesaj': 'Önce arkadaş olmalısınız.'}
        try:
            c.execute('INSERT INTO hediye VALUES(?,?,?,NULL)', (uid, hedef, _gun()))
            c.commit()
        except sqlite3.IntegrityError:
            return {'ok': False, 'mesaj': 'Bugün bu arkadaşına hediye gönderdin.'}
    finally:
        c.close()
    bildir(dizin, hedef, '🎁 Sana hediye var!', f'{_ad(dizin, uid)} sana {HEDIYE_ALTIN} altın gönderdi. Gir ve al!')
    return {'ok': True}


def hediye_al(dizin: Path, uid: str):
    gun = _gun()
    c = _db(dizin)
    try:
        alinan = c.execute('SELECT count(*) FROM hediye WHERE alan = ? AND alindi IS NOT NULL AND date(alindi + 10800, "unixepoch") = ?',
                           (uid, gun)).fetchone()[0]
        hak = max(0, GUNLUK_HEDIYE_SINIRI - alinan)
        rows = c.execute('SELECT gonderen, gun FROM hediye WHERE alan = ? AND alindi IS NULL ORDER BY gun LIMIT ?', (uid, hak)).fetchall()
        t = time.time()
        for g, d in rows:
            c.execute('UPDATE hediye SET alindi = ? WHERE gonderen = ? AND alan = ? AND gun = ?', (t, g, uid, d))
        c.commit()
    finally:
        c.close()
    return {'ok': True, 'adet': len(rows), 'altin': len(rows) * HEDIYE_ALTIN}


def meydan_oku(dizin: Path, uid: str, kod: str, duello: str, mod: str):
    hedef = _kod_uid(dizin, kod or '')
    if not hedef or not duello:
        return {'ok': False, 'mesaj': 'Oyuncu bulunamadı.'}
    c = _db(dizin)
    try:
        if not c.execute('SELECT 1 FROM arkadas WHERE a = ? AND b = ?', (uid, hedef)).fetchone():
            return {'ok': False, 'mesaj': 'Önce arkadaş olmalısınız.'}
        c.execute('INSERT OR REPLACE INTO meydan VALUES(?,?,?,?,?)', (uid, hedef, duello[:12], (mod or '')[:20], time.time()))
        c.commit()
    finally:
        c.close()
    bildir(dizin, hedef, '⚔️ Düello daveti!', f'{_ad(dizin, uid)} sana meydan okudu. Kabul et ve yen!')
    return {'ok': True}


def meydan_sil(dizin: Path, uid: str, duello: str):
    c = _db(dizin)
    try:
        c.execute('DELETE FROM meydan WHERE alan = ? AND kod = ?', (uid, duello[:12]))
        c.commit()
    finally:
        c.close()
    return {'ok': True}
