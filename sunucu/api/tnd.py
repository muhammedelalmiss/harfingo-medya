"""Türkiye Ne Diyor?: her gün bir soru, en çok verilen 6 cevabı tahmin et (Aileler Yarışı tarzı).

 - Sorular icerik/tnd.json'da (başlangıç yüzdeleri tahmin). Oyuncular bir sonraki günün sorusuna kendi cevabını
   yazar; o günün yüzdeleri = başlangıç (50 sanal kişi) + gerçek oyuncu cevapları. Sıralama buna göre değişir.
 - Eşleştirme istemciyle aynı kuralla (eslestir): tam yazım, eş yazımlar, tek kelimelik cevaplarda +4 harfe kadar ek.
 - Eşleşmeyen cevaplar saklanır (yeni cevap adayları; elle/otomatik listeye alınabilir).
"""
import json
import re
import sqlite3
import time
from datetime import date, timedelta
from pathlib import Path

BAS = date(2026, 12, 22)          # 1. sorunun günü
SANAL = 50                        # başlangıç yüzdelerinin ağırlığı (kişi)
_KAYNAK = Path(__file__).resolve().parent.parent / 'icerik' / 'tnd.json'
_ONBELLEK = [0.0, None]


def tr(t=None):
    return time.gmtime((t or time.time()) + 3 * 3600)


def bugun(t=None) -> date:
    g = tr(t)
    return date(g.tm_year, g.tm_mon, g.tm_mday)


def _sorular():
    try:
        m = _KAYNAK.stat().st_mtime
    except OSError:
        return []
    if _ONBELLEK[0] != m:
        _ONBELLEK[:] = [m, json.loads(_KAYNAK.read_text(encoding='utf-8'))['sorular']]
    return _ONBELLEK[1]


def soru(gun: date):
    s = _sorular()
    if not s:
        return None
    return s[(gun - BAS).days % len(s)]


def norm(s: str) -> str:
    s = ''.join({'i': 'İ', 'ı': 'I'}.get(ch, ch) for ch in (s or '')).upper()
    s = re.sub(r'[^A-ZÇĞİÖŞÜ ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def _uyar(g: str, c: str) -> bool:
    if not c:
        return False
    if g == c or g.replace(' ', '') == c.replace(' ', ''):
        return True
    if ' ' in c:
        return False
    for w in g.split(' '):
        if w == c or (len(c) >= 4 and w.startswith(c) and len(w) - len(c) <= 4):
            return True
    return False


def eslestir(metin: str, cevaplar: list, haric=()) -> str | None:
    g = norm(metin)
    if len(g) < 2:
        return None
    for c in cevaplar:
        if c['k'] in haric:
            continue
        if any(_uyar(g, norm(x)) for x in [c['k'], *c.get('e', [])]):
            return c['k']
    return None


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'tnd.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS cevap(gun TEXT, uid TEXT, metin TEXT, eslesen TEXT, zaman REAL, PRIMARY KEY(gun, uid));
        CREATE TABLE IF NOT EXISTS skor(gun TEXT, uid TEXT, puan INT, PRIMARY KEY(gun, uid));
    ''')
    return c


def _dagilim(c, gun: date, s):
    """Başlangıç yüzdeleri + gerçek cevaplar → güncel yüzdeler (toplam 100, büyükten küçüğe)."""
    sayi = {x['k']: x['p'] * SANAL / 100 for x in s['cevaplar']}
    for k, n in c.execute('SELECT eslesen, count(*) FROM cevap WHERE gun = ? AND eslesen IS NOT NULL GROUP BY eslesen',
                          (gun.isoformat(),)):
        if k in sayi:
            sayi[k] += n
    top = sum(sayi.values()) or 1
    out = [{**x, 'p': max(1, round(100 * sayi[x['k']] / top))} for x in s['cevaplar']]
    fark = 100 - sum(x['p'] for x in out)
    out.sort(key=lambda x: -x['p'])
    out[0]['p'] += fark
    return out


def durum(dizin: Path, uid: str = '', t=None):
    g = bugun(t)
    s, y = soru(g), soru(g + timedelta(days=1))
    if not s:
        return {'ok': False}
    c = _db(dizin)
    try:
        cevaplar = _dagilim(c, g, s)
        gercek = c.execute('SELECT count(*) FROM cevap WHERE gun = ?', (g.isoformat(),)).fetchone()[0]
        oy, ort = c.execute('SELECT count(*), coalesce(avg(puan), 0) FROM skor WHERE gun = ?', (g.isoformat(),)).fetchone()
        yazdi = bool(uid and c.execute('SELECT 1 FROM cevap WHERE gun = ? AND uid = ?',
                                       ((g + timedelta(days=1)).isoformat(), uid)).fetchone())
    finally:
        c.close()
    return {'ok': True, 'gun': g.isoformat(), 'no': (g - BAS).days + 1, 'soru': s['soru'], 'cevaplar': cevaplar,
            'anket': gercek + SANAL, 'oynayan': oy, 'ortalama': round(ort),
            'yarin': {'gun': (g + timedelta(days=1)).isoformat(), 'soru': y['soru'], 'yazdi': yazdi}}


def cevap_yaz(dizin: Path, uid: str, gun: str, metin: str, t=None):
    yarin = bugun(t) + timedelta(days=1)
    if gun != yarin.isoformat():
        return {'ok': False, 'mesaj': 'Bu soru değişti, yarının sorusuna bak.'}
    m = norm(metin)[:40]
    if len(m) < 2:
        return {'ok': False, 'mesaj': 'Bir cevap yaz.'}
    from isim_filtre import uygunsuz
    if uygunsuz(m.replace(' ', '')):
        return {'ok': False, 'mesaj': 'Bu cevabı alamıyoruz.'}
    s = soru(yarin)
    k = eslestir(m, s['cevaplar']) if s else None
    c = _db(dizin)
    try:
        c.execute('INSERT OR REPLACE INTO cevap(gun, uid, metin, eslesen, zaman) VALUES (?, ?, ?, ?, ?)',
                  (gun, uid, m, k, time.time()))
        c.commit()
    finally:
        c.close()
    return {'ok': True}


def skor_yaz(dizin: Path, uid: str, gun: str, puan: int, t=None):
    if gun != bugun(t).isoformat():
        return {'ok': False}
    c = _db(dizin)
    try:
        c.execute('INSERT OR IGNORE INTO skor(gun, uid, puan) VALUES (?, ?, ?)', (gun, uid, max(0, min(100, int(puan)))))
        c.commit()
        oy, ort = c.execute('SELECT count(*), coalesce(avg(puan), 0) FROM skor WHERE gun = ?', (gun,)).fetchone()
        alt = c.execute('SELECT count(*) FROM skor WHERE gun = ? AND puan < ?', (gun, puan)).fetchone()[0]
    finally:
        c.close()
    return {'ok': True, 'oynayan': oy, 'ortalama': round(ort), 'gectin': round(100 * alt / oy) if oy > 1 else None}


def eslesmeyenler(dizin: Path, gun: str):
    """Listeye girmeyen oyuncu cevapları (en çok yazılandan): yeni cevap adayları."""
    c = _db(dizin)
    try:
        return c.execute('SELECT metin, count(*) n FROM cevap WHERE gun = ? AND eslesen IS NULL GROUP BY metin ORDER BY n DESC LIMIT 15',
                         (gun,)).fetchall()
    finally:
        c.close()
