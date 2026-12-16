"""Düello Arenası: rastgele rakiple, kupalı ve ligli günlük düello.

Rakip "hayalet"tir: aynı moddaki bulmacayı daha önce oynamış gerçek bir oyuncunun kaydı. Böylece iki oyuncunun aynı anda
çevrimiçi olması gerekmez; rakibin skoru ve kelimeleri maçtan sonra gösterilir. Uygun hayalet yoksa bota karşı oynanır.

Kurallar
 - Günde GUNLUK_HAK sıralamalı maç (yarın yenilenir). Yarıda bırakılan maç yenilgi sayılır.
 - Kupa: galibiyet +20 (+seri bonusu, en çok +10), beraberlik +5, yenilgi -10 (0'ın altına inmez). Bota karşı galibiyet +12.
 - Ligler kupaya göre: Bronz 0, Gümüş 200, Altın 500, Elmas 1000, Usta 2000.
 - Altın: galibiyet 15, günün ilk galibiyeti +30 ek; beraberlik 5. (Uygulama ekler; sunucu miktarı söyler.)
 - Her galibiyet oyuncunun memleketine 25 puan yazar (Memleket yarışı).
 - Haftalık: haftada en çok kupa kazanan ilk 3'e pazartesi gecesi 150 / 90 / 60 altın (harfingo-pushla).
"""
import hashlib, json, random, secrets, sqlite3, time
from pathlib import Path

from isim_filtre import temiz_ad

MODLAR = ('classic', 'long', 'target', 'anagram')
GUNLUK_HAK = 5
LIGLER = ((2000, 'Usta'), (1000, 'Elmas'), (500, 'Altın'), (200, 'Gümüş'), (0, 'Bronz'))
PUAN_UST = {'classic': 1500, 'long': 200, 'target': 2000, 'anagram': 200}
HAFTA_ODUL = (150, 90, 60)
YARIM_SN = 240   # bu kadar süre bitirilmeyen maç yarıda bırakılmış sayılır


def tr(t=None):
    return time.gmtime((t or time.time()) + 3 * 3600)


def gun_anahtari(t=None):
    return time.strftime('%Y-%m-%d', tr(t))


def hafta_anahtari(t=None):
    return time.strftime('%G-W%V', tr(t))


def lig(kupa):
    for alt, ad in LIGLER:
        if kupa >= alt:
            return ad
    return 'Bronz'


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'arena.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS oyuncu(uid TEXT PRIMARY KEY, ad TEXT, il INT, kupa INT DEFAULT 0, en_yuksek INT DEFAULT 0,
                                          seri INT DEFAULT 0, mac INT DEFAULT 0, galibiyet INT DEFAULT 0);
        CREATE TABLE IF NOT EXISTS mac(id TEXT PRIMARY KEY, uid TEXT, gun TEXT, hafta TEXT, mod TEXT, seed INT, bulmaca TEXT,
                                       rakip_mac TEXT, bot INT, puan INT, kelimeler TEXT, rakip_puan INT, sonuc TEXT,
                                       kupa_degisim INT, altin INT, basla REAL, bitis REAL);
        CREATE INDEX IF NOT EXISTS mac_hayalet ON mac(mod, bitis);
        CREATE INDEX IF NOT EXISTS mac_oyuncu ON mac(uid, gun);
        CREATE TABLE IF NOT EXISTS hafta(hafta TEXT, uid TEXT, kupa INT DEFAULT 0, galibiyet INT DEFAULT 0, PRIMARY KEY(hafta, uid));
        CREATE TABLE IF NOT EXISTS bitti(anahtar TEXT PRIMARY KEY, zaman REAL);
    ''')
    return c


def _oyuncu(c, uid, ad='', il=0):
    r = c.execute('SELECT ad, il, kupa, en_yuksek, seri, mac, galibiyet FROM oyuncu WHERE uid = ?', (uid,)).fetchone()
    if not r:
        c.execute('INSERT INTO oyuncu(uid, ad, il) VALUES(?,?,?)', (uid, temiz_ad((ad or '')[:16]), il or 0))
        r = (temiz_ad((ad or '')[:16]), il or 0, 0, 0, 0, 0, 0)
    elif (ad and ad[:16] != r[0]) or (il and il != r[1]):
        c.execute('UPDATE oyuncu SET ad = ?, il = ? WHERE uid = ?', (temiz_ad((ad or r[0])[:16]), il or r[1], uid))
        r = (temiz_ad((ad or r[0])[:16]), il or r[1]) + tuple(r[2:])
    return dict(zip(('ad', 'il', 'kupa', 'en_yuksek', 'seri', 'mac', 'galibiyet'), r))


def _bugun_mac(c, uid, gun):
    return c.execute('SELECT COUNT(*) FROM mac WHERE uid = ? AND gun = ?', (uid, gun)).fetchone()[0]


def _ilk_galibiyet_alindi(c, uid, gun):
    return c.execute("SELECT 1 FROM mac WHERE uid = ? AND gun = ? AND sonuc = 'kazandi' LIMIT 1", (uid, gun)).fetchone() is not None


def _sonuclandir(c, m, puan, kelimeler, bulmaca, bot_puan, t):
    """m: mac satırı (dict). Kupa/altın hesaplar ve yazar; sonucu döner."""
    uid, gun = m['uid'], m['gun']
    o = _oyuncu(c, uid)
    puan = max(0, min(int(puan or 0), PUAN_UST.get(m['mod'], 1500)))
    rakip_kelime = []
    if m['bot']:
        rakip_puan = max(0, min(int(bot_puan or 0), PUAN_UST.get(m['mod'], 1500)))
    else:
        r = c.execute('SELECT puan, kelimeler FROM mac WHERE id = ?', (m['rakip_mac'],)).fetchone()
        rakip_puan = int(r[0] or 0) if r else 0
        try:
            rakip_kelime = json.loads(r[1] or '[]')[:60] if r else []
        except ValueError:
            rakip_kelime = []
    sonuc = 'kazandi' if puan > rakip_puan else ('berabere' if puan == rakip_puan else 'kaybetti')
    ilk = sonuc == 'kazandi' and not _ilk_galibiyet_alindi(c, uid, gun)
    if sonuc == 'kazandi':
        seri = o['seri'] + 1
        dk = (12 if m['bot'] else 20) + min(10, 2 * (seri - 1))
        altin = 15 + (30 if ilk else 0)
    elif sonuc == 'berabere':
        seri, dk, altin = o['seri'], 5, 5
    else:
        seri, dk, altin = 0, -min(10, o['kupa']), 0
    kupa = max(0, o['kupa'] + dk)
    c.execute('UPDATE oyuncu SET kupa = ?, en_yuksek = MAX(en_yuksek, ?), seri = ?, mac = mac + 1, galibiyet = galibiyet + ? WHERE uid = ?',
              (kupa, kupa, seri, 1 if sonuc == 'kazandi' else 0, uid))
    c.execute('INSERT INTO hafta(hafta, uid, kupa, galibiyet) VALUES(?,?,?,?) ON CONFLICT(hafta, uid) DO UPDATE SET '
              'kupa = kupa + excluded.kupa, galibiyet = galibiyet + excluded.galibiyet',
              (m['hafta'], uid, max(0, dk), 1 if sonuc == 'kazandi' else 0))
    c.execute('UPDATE mac SET puan = ?, kelimeler = ?, bulmaca = COALESCE(bulmaca, ?), rakip_puan = ?, sonuc = ?, kupa_degisim = ?, '
              'altin = ?, bitis = ? WHERE id = ?',
              (puan, json.dumps([str(k)[:12] for k in (kelimeler or [])][:80], ensure_ascii=False), (bulmaca or None) if not m['bulmaca'] else None,
               rakip_puan, sonuc, dk, altin, t, m['id']))
    return {'sonuc': sonuc, 'puan': puan, 'rakip_puan': rakip_puan, 'rakip_kelimeler': rakip_kelime, 'kupa': kupa, 'kupa_degisim': dk,
            'lig': lig(kupa), 'seri': seri, 'altin': altin, 'ilk_galibiyet': ilk, 'il': o['il']}


def _yarim_kalanlar(c, uid, t):
    """Süresi geçmiş, bitirilmemiş maçları 0 puanla sonuçlandırır."""
    for r in c.execute('SELECT id, uid, gun, hafta, mod, seed, bulmaca, rakip_mac, bot FROM mac WHERE uid = ? AND bitis IS NULL AND basla < ?',
                       (uid, t - YARIM_SN)).fetchall():
        m = dict(zip(('id', 'uid', 'gun', 'hafta', 'mod', 'seed', 'bulmaca', 'rakip_mac', 'bot'), r))
        _sonuclandir(c, m, 0, [], None, 1, t)


def durum(dizin: Path, uid, t=None):
    t = t or time.time(); gun, hafta = gun_anahtari(t), hafta_anahtari(t)
    c = _db(dizin)
    try:
        _yarim_kalanlar(c, uid, t)
        o = _oyuncu(c, uid); c.commit()
        ilk10 = c.execute('SELECT o.ad, o.il, h.kupa, h.galibiyet, h.uid FROM hafta h JOIN oyuncu o ON o.uid = h.uid '
                          'WHERE h.hafta = ? AND h.kupa > 0 ORDER BY h.kupa DESC, h.galibiyet DESC LIMIT 10', (hafta,)).fetchall()
        ben = c.execute('SELECT kupa FROM hafta WHERE hafta = ? AND uid = ?', (hafta, uid)).fetchone()
        sira = None
        if ben and ben[0] > 0:
            sira = c.execute('SELECT COUNT(*) FROM hafta WHERE hafta = ? AND kupa > ?', (hafta, ben[0])).fetchone()[0] + 1
        bugun = _bugun_mac(c, uid, gun)
        ilk = _ilk_galibiyet_alindi(c, uid, gun)
    finally:
        c.close()
    return {'kupa': o['kupa'], 'lig': lig(o['kupa']), 'en_yuksek': o['en_yuksek'], 'seri': o['seri'], 'mac': o['mac'],
            'galibiyet': o['galibiyet'], 'bugun': bugun, 'hak': GUNLUK_HAK, 'ilk_galibiyet_alindi': ilk,
            'hafta_sira': sira, 'hafta_kupa': ben[0] if ben else 0,
            'ilk10': [{'ad': temiz_ad(a or 'Oyuncu'), 'il': il, 'kupa': k, 'galibiyet': g, 'ben': u == uid} for a, il, k, g, u in ilk10],
            'lig_sinirlari': [[alt, ad] for alt, ad in reversed(LIGLER)], 'hafta_odul': HAFTA_ODUL}


def basla(dizin: Path, uid, ad, il, t=None):
    t = t or time.time(); gun, hafta = gun_anahtari(t), hafta_anahtari(t)
    c = _db(dizin)
    try:
        _yarim_kalanlar(c, uid, t)
        o = _oyuncu(c, uid, ad, il)
        n = _bugun_mac(c, uid, gun)
        if n >= GUNLUK_HAK:
            c.commit()
            return {'ok': False, 'mesaj': f'Bugünkü {GUNLUK_HAK} arena maçını oynadın. Yarın yeni maçlar seni bekliyor!', 'bitti': True}
        acik = c.execute('SELECT id FROM mac WHERE uid = ? AND bitis IS NULL', (uid,)).fetchone()
        if acik:   # aynı anda tek maç: açık kalanı yenilgi say
            m = c.execute('SELECT id, uid, gun, hafta, mod, seed, bulmaca, rakip_mac, bot FROM mac WHERE id = ?', (acik[0],)).fetchone()
            _sonuclandir(c, dict(zip(('id', 'uid', 'gun', 'hafta', 'mod', 'seed', 'bulmaca', 'rakip_mac', 'bot'), m)), 0, [], None, 1, t)
            n += 1
            if n >= GUNLUK_HAK:
                c.commit()
                return {'ok': False, 'mesaj': f'Bugünkü {GUNLUK_HAK} arena maçını oynadın. Yarın yeni maçlar seni bekliyor!', 'bitti': True}
        h = int(hashlib.sha256(f'{uid}:{gun}:{n}'.encode()).hexdigest(), 16)
        mod = MODLAR[h % len(MODLAR)]
        gordugu = {r[0] for r in c.execute('SELECT m2.uid FROM mac m JOIN mac m2 ON m2.id = m.rakip_mac WHERE m.uid = ? AND m.gun = ?', (uid, gun))}
        # Hayalet: son 14 günde bu modu bitirmiş, 0'dan büyük puanlı, başka oyuncu; kupası yakın olanlar öncelikli.
        adaylar = c.execute('SELECT m.id, m.uid, m.seed, m.bulmaca, o.ad, o.il, o.kupa FROM mac m JOIN oyuncu o ON o.uid = m.uid '
                            'WHERE m.mod = ? AND m.bitis > ? AND m.puan > 0 AND m.uid != ? AND m.bulmaca IS NOT NULL '
                            'ORDER BY ABS(o.kupa - ?) LIMIT 40', (mod, t - 14 * 86400, uid, o['kupa'])).fetchall()
        adaylar = [a for a in adaylar if a[1] not in gordugu] or adaylar
        rnd = random.Random(h)
        mac_id = secrets.token_hex(8)
        if adaylar:
            a = rnd.choice(adaylar[:8])
            rakip = {'ad': temiz_ad(a[4] or 'Oyuncu'), 'il': a[5], 'kupa': a[6], 'lig': lig(a[6]), 'bot': False}
            seed, bulmaca, rakip_mac, bot = a[2], a[3], a[0], 0
        else:
            seed = h % 1000000
            rakip = {'ad': rnd.choice(['Harfo', 'Kelimatik', 'Bot Ali', 'Bot Ayşe', 'Hızlı Bot']), 'il': 0,
                     'kupa': o['kupa'], 'lig': lig(o['kupa']), 'bot': True}
            bulmaca, rakip_mac, bot = None, None, 1
        c.execute('INSERT INTO mac(id, uid, gun, hafta, mod, seed, bulmaca, rakip_mac, bot, basla) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (mac_id, uid, gun, hafta, mod, seed, bulmaca, rakip_mac, bot, t))
        c.commit()
        return {'ok': True, 'mac': mac_id, 'mod': mod, 'seed': seed, 'bulmaca': bulmaca, 'rakip': rakip,
                'kalan': GUNLUK_HAK - n - 1, 'kupa': o['kupa'], 'lig': lig(o['kupa'])}
    finally:
        c.close()


def bitir(dizin: Path, uid, mac_id, puan, kelimeler, bulmaca, bot_puan, t=None):
    t = t or time.time()
    c = _db(dizin)
    try:
        r = c.execute('SELECT id, uid, gun, hafta, mod, seed, bulmaca, rakip_mac, bot, bitis FROM mac WHERE id = ? AND uid = ?',
                      (str(mac_id)[:32], uid)).fetchone()
        if not r:
            return {'ok': False, 'mesaj': 'Maç bulunamadı.'}
        m = dict(zip(('id', 'uid', 'gun', 'hafta', 'mod', 'seed', 'bulmaca', 'rakip_mac', 'bot', 'bitis'), r))
        if m['bitis'] is not None:
            x = c.execute('SELECT puan, rakip_puan, sonuc, kupa_degisim, altin FROM mac WHERE id = ?', (m['id'],)).fetchone()
            o = _oyuncu(c, uid)
            return {'ok': True, 'tekrar': True, 'puan': x[0], 'rakip_puan': x[1], 'sonuc': x[2], 'kupa_degisim': x[3], 'altin': 0,
                    'kupa': o['kupa'], 'lig': lig(o['kupa']), 'seri': o['seri'], 'rakip_kelimeler': [], 'ilk_galibiyet': False,
                    'kalan': max(0, GUNLUK_HAK - _bugun_mac(c, uid, m['gun']))}
        if bulmaca and len(str(bulmaca)) > 20000:
            bulmaca = None
        s = _sonuclandir(c, m, puan, kelimeler, bulmaca, bot_puan, t)
        c.commit()
        s.update(ok=True, kalan=max(0, GUNLUK_HAK - _bugun_mac(c, uid, m['gun'])))
        return s
    finally:
        c.close()


def hafta_sonu(dizin: Path, hafta):
    """Biten haftanın ilk 3'ü [(uid, il, kupa, sira)]; bir kez döner, sonra None."""
    c = _db(dizin)
    try:
        if c.execute('SELECT 1 FROM bitti WHERE anahtar = ?', ('hafta:' + hafta,)).fetchone():
            return None
        r = c.execute('SELECT h.uid, o.il, h.kupa FROM hafta h JOIN oyuncu o ON o.uid = h.uid WHERE h.hafta = ? AND h.kupa > 0 '
                      'ORDER BY h.kupa DESC, h.galibiyet DESC LIMIT 3', (hafta,)).fetchall()
        c.execute('INSERT INTO bitti VALUES(?,?)', ('hafta:' + hafta, time.time())); c.commit()
        return [(u, il, k, i + 1) for i, (u, il, k) in enumerate(r)]
    finally:
        c.close()
