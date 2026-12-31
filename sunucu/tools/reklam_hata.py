"""Oyuncunun reklama basıp izleyemediği durumlar (/v1/hata, alan=reklam) → sabah özetindeki satırlar."""
import sqlite3

DB = '/var/lib/harfingo/oyuncu_durum.db'
ACIKLAMA = {
    'ag': 'internet yok ya da reklam engelleyici',
    'dolum': 'Google uygun reklam bulamadı',
    'sure': '8 saniyede inmedi',
    'yukleme': 'reklam yüklenemedi',
    'izin': 'reklam izni alınamadı',
    'gosterim': 'indi ama açılamadı',
}


def ozet_satirlari(bas, son, db=DB):
    c = sqlite3.connect(f'file:{db}?mode=ro', uri=True, timeout=5)
    try:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reklam_hata'").fetchone():
            return []
        satir = c.execute('SELECT r.uid, d.ad, r.kod FROM reklam_hata r LEFT JOIN durum d ON d.uid = r.uid '
                          'WHERE r.zaman >= ? AND r.zaman < ?', (bas, son)).fetchall()
    finally:
        c.close()
    if not satir:
        return []
    kisi, kodlar = {}, {}
    for uid, ad, kod in satir:
        tur = (kod or '').split(':')[0]
        kisi.setdefault(uid, [ad or 'adsız oyuncu', set()])[1].add(tur)
        kodlar[tur] = kodlar.get(tur, 0) + 1
    out = [f'🚫 Reklam izleyemeyen: {len(kisi)} oyuncu, {len(satir)} deneme']
    out += [f'   • {ACIKLAMA.get(t, "başka hata")}: {n}' for t, n in sorted(kodlar.items(), key=lambda x: -x[1])]
    adlar = [f'{ad} ({", ".join(sorted(ACIKLAMA.get(t, t or "?") for t in turler))})' for ad, turler in list(kisi.values())[:8]]
    return out + ['   ' + ' · '.join(adlar) + (' …' if len(kisi) > 8 else '')]
