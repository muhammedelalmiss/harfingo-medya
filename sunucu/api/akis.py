"""Yeni oyuncu akışı: ilk oturumdaki adımlar (OYNA, karşılama, bölüm başlangıçları, kazanma penceresi seçimi, ana ekran).
Yalnız ilk 12 bölümdeki oyuncular gönderir; kişisel veri yok (misafir kimliği + adım adı)."""
import re, sqlite3, time
from pathlib import Path

ADIM = re.compile(r'^[a-z_]{2,24}(:[0-9a-z_]{1,16})?$')


def _db(dizin: Path):
    c = sqlite3.connect(dizin / 'akis.db', timeout=5)
    c.execute('CREATE TABLE IF NOT EXISTS akis (uid TEXT, adim TEXT, an REAL)')
    c.execute('CREATE INDEX IF NOT EXISTS akis_uid ON akis(uid, adim)')
    return c


def kaydet(dizin: Path, uid: str, adimlar) -> bool:
    if not isinstance(uid, str) or not 6 <= len(uid) <= 64 or not isinstance(adimlar, list):
        return False
    temiz = [a for a in adimlar[:20] if isinstance(a, str) and ADIM.match(a)]
    if not temiz:
        return False
    c = _db(dizin)
    with c:
        c.executemany('INSERT INTO akis VALUES (?,?,?)', [(uid, a, time.time()) for a in temiz])
    c.close()
    return True


def rapor(dizin: Path, gun: int = 7) -> str:
    """Son N günde akış gönderen oyuncular: her adıma ulaşan farklı oyuncu sayısı (ilk ulaşma sırasına göre)."""
    try:
        c = _db(dizin)
        rows = c.execute("SELECT adim, COUNT(DISTINCT uid), MIN(an) FROM akis WHERE an > ? AND adim NOT LIKE 'satis%' GROUP BY adim ORDER BY 3",
                         (time.time() - gun * 86400,)).fetchall()
        toplam = c.execute('SELECT COUNT(DISTINCT uid) FROM akis WHERE an > ?', (time.time() - gun * 86400,)).fetchone()[0]
        c.close()
    except sqlite3.Error as e:
        return f'== AKIŞ: okunamadı ({e})'
    sat = [f'== YENİ OYUNCU AKIŞI (son {gun} gün, {toplam} oyuncu): adım | ulaşan oyuncu']
    sat += [f'{a} | {n}' for a, n, _ in sorted(rows, key=lambda r: (-r[1], r[2]))]
    return '\n'.join(sat)



def satis_rapor(dizin: Path, gun: int = 30) -> str:
    """Satış hunisi: mağaza açılışı → paket dokunuşu → tamamlanan / vazgeçilen / hatalı ödeme; altın yetmedi penceresi ve seçimi."""
    try:
        c = _db(dizin)
        rows = c.execute("SELECT adim, COUNT(DISTINCT uid), COUNT(*) FROM akis WHERE an > ? AND adim LIKE 'satis%' GROUP BY adim",
                         (time.time() - gun * 86400,)).fetchall()
        c.close()
    except sqlite3.Error as e:
        return f'== SATIŞ HUNİSİ: okunamadı ({e})'
    sira = ['satis_magaza', 'satis_yetmedi', 'satis_yetmedi_sec', 'satis_paket', 'satis_vazgec', 'satis_hata', 'satis_tamam']
    rows.sort(key=lambda r: (sira.index(r[0].split(':')[0]) if r[0].split(':')[0] in sira else 99, -r[1]))
    sat = [f'== SATIŞ HUNİSİ (son {gun} gün): adım | oyuncu | oturum']
    sat += [f'{a} | {n} | {t}' for a, n, t in rows]
    if len(sat) == 1:
        sat.append('(henüz veri yok: yeni sürüm yayıldıkça dolar)')
    return '\n'.join(sat)
