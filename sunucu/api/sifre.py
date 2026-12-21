"""Haftanın Şifresi: her hafta (pazartesi-pazar) 7 harfli gizli bir kelime.

 - Oyuncu her gün 3 bölüm (ya da Bil Bakalım / Günün Kelimesi) bitirince o günün harfini kazanır (istemci sayar).
 - Harflerin sırası ve yeri haftaya göre sabittir; sunucu yalnız bugüne kadarki günlerin harflerini verir.
 - Tahmin sunucuda doğrulanır: haftada en çok 3 tahmin. Doğru bilen sıraya girer, memleketine +100 puan.
 - Ödül istemcide hesaplanır: 300 + gizli kalan harf başına 100 altın (az harfle çözen çok kazanır).
"""
import hashlib
import sqlite3
import time
from pathlib import Path

UZUNLUK = 7
TAHMIN_HAKKI = 3
MEMLEKET_PUAN = 100


def tr(t=None):
    return time.gmtime((t or time.time()) + 3 * 3600)


def hafta_anahtari(t=None):
    return time.strftime('%G-W%V', tr(t))


def gun_no(t=None):
    """1 = pazartesi … 7 = pazar (İstanbul)."""
    return tr(t).tm_wday + 1


_ADAY = None


def _adaylar():
    """Bilinen 7 harfli kelimeler: içerik sözlüğü ∩ bilinirlik puanı ≥ 4 (fiil mastarları hariç; il adları dahil)."""
    global _ADAY
    if _ADAY is None:
        import json
        kok = Path(__file__).resolve().parent.parent
        try:
            sozluk = json.loads((kok / 'icerik' / 'levels.json').read_text(encoding='utf-8'))['dictionary']
            puan = json.loads((kok / 'tools' / 'kelime_puanlari.json').read_text(encoding='utf-8'))
            yasak = set(json.loads((kok / 'tools' / 'kelime_kurallari.json').read_text(encoding='utf-8')).get('izgaraya_girmez', []))
        except (OSError, ValueError, KeyError):
            sozluk, puan, yasak = [], {}, set()
        _ADAY = sorted(w for w in set(sozluk) if len(w) == UZUNLUK and w not in yasak and puan.get(w, 0) >= 4.0
                       and len(set(w)) >= 5 and not w.endswith(('MAK', 'MEK')))
    return _ADAY


def kelime(hafta):
    a = _adaylar()
    if not a:
        return 'KELEBEK'
    h = int(hashlib.sha256(('harfingo-sifre-' + hafta).encode()).hexdigest(), 16)
    return a[h % len(a)]


def sira(hafta):
    """Günlere göre açılacak harf konumları (0..6), haftaya göre karışık."""
    poz = list(range(UZUNLUK))
    h = int(hashlib.sha256(('harfingo-sifre-sira-' + hafta).encode()).hexdigest(), 16)
    for i in range(UZUNLUK - 1, 0, -1):
        h, j = divmod(h, i + 1)
        poz[i], poz[j] = poz[j], poz[i]
    return poz


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'sifre.db', timeout=10)
    c.executescript('''
        CREATE TABLE IF NOT EXISTS tahmin(hafta TEXT, uid TEXT, adet INT, cozdu REAL, PRIMARY KEY(hafta, uid));
    ''')
    return c


def _onceki_hafta(t=None):
    return hafta_anahtari((t or time.time()) - 7 * 86400)


def durum(dizin: Path, uid: str = '', t=None):
    hf = hafta_anahtari(t)
    w, poz, bugun = kelime(hf), sira(hf), gun_no(t)
    c = _db(dizin)
    try:
        cozen = c.execute('SELECT count(*) FROM tahmin WHERE hafta = ? AND cozdu IS NOT NULL', (hf,)).fetchone()[0]
        r = c.execute('SELECT adet, cozdu FROM tahmin WHERE hafta = ? AND uid = ?', (hf, uid)).fetchone() if uid else None
    finally:
        c.close()
    kalan_sn = 0
    g = tr(t)
    kalan_sn = (7 - bugun) * 86400 + (86400 - (g.tm_hour * 3600 + g.tm_min * 60 + g.tm_sec))
    return {
        'hafta': hf, 'uzunluk': UZUNLUK, 'gun': bugun,
        'harfler': [{'gun': i + 1, 'poz': poz[i], 'harf': w[poz[i]]} for i in range(bugun)],
        'cozen': cozen, 'hak': TAHMIN_HAKKI - (r[0] if r else 0), 'cozdu': bool(r and r[1]),
        'kalan_sn': kalan_sn, 'gecen_hafta': kelime(_onceki_hafta(t)),
        'cevap': w if (r and r[1]) else None,
    }


def _tr_buyuk(s: str) -> str:
    return ''.join({'i': 'İ', 'ı': 'I'}.get(ch, ch) for ch in s).upper().strip()


def tahmin(dizin: Path, uid: str, hafta: str, metin: str, t=None):
    hf = hafta_anahtari(t)
    if hafta != hf:
        return {'ok': False, 'mesaj': 'Bu haftanın şifresi değişti. Yeni şifreye bak!'}
    g = _tr_buyuk(metin or '')
    c = _db(dizin)
    try:
        r = c.execute('SELECT adet, cozdu FROM tahmin WHERE hafta = ? AND uid = ?', (hf, uid)).fetchone()
        adet, cozdu = (r[0], r[1]) if r else (0, None)
        if cozdu:
            return {'ok': True, 'dogru': True, 'zaten': True, 'cevap': kelime(hf)}
        if adet >= TAHMIN_HAKKI:
            return {'ok': False, 'mesaj': 'Bu haftaki 3 tahmin hakkın bitti. Pazartesi yeni şifre!'}
        dogru = g == kelime(hf)
        zaman = time.time() if dogru else None
        c.execute('INSERT INTO tahmin(hafta, uid, adet, cozdu) VALUES (?, ?, 1, ?) '
                  'ON CONFLICT(hafta, uid) DO UPDATE SET adet = adet + 1, cozdu = excluded.cozdu', (hf, uid, zaman))
        c.commit()
        s = c.execute('SELECT count(*) FROM tahmin WHERE hafta = ? AND cozdu IS NOT NULL', (hf,)).fetchone()[0] if dogru else None
    finally:
        c.close()
    return {'ok': True, 'dogru': dogru, 'hak': TAHMIN_HAKKI - adet - 1, 'sira': s, 'cevap': kelime(hf) if dogru else None}
