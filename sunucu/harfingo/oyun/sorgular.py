"""Oyun içeriği sorguları — içerik üretiminde ve Instagram'da tekrar/tutarlılık kontrolleri için."""


def kelime(c, k):
    """Bir kelimenin sözlük durumu ve kullanıldığı iller."""
    return c.execute('SELECT * FROM oyun.kelime_kullanimi WHERE kelime = %s', (k.upper(),)).fetchone()


def harf_seti_kullanildi_mi(c, harfler):
    """Aynı harf seti (sırası önemsiz) daha önce bir bulmacada kullanıldı mı?"""
    return c.execute('SELECT kimlik, il_plaka, tur FROM oyun.bulmaca WHERE harf_anahtari = %s ORDER BY id',
                     (''.join(sorted(harfler.upper())),)).fetchall()


def il_ozeti(c):
    """İl başına bulmaca, farklı kelime ve gece üretilen set sayısı."""
    return c.execute("""
      SELECT i.plaka, i.ad,
             count(DISTINCT b.id) FILTER (WHERE b.tur='seviye' AND b.aktif) AS seviye,
             count(DISTINCT bk.kelime_id) AS farkli_kelime,
             count(DISTINCT b.gecerli_gun) FILTER (WHERE b.kaynak='uretilen') AS uretilen_gun
      FROM oyun.il i LEFT JOIN oyun.bulmaca b ON b.il_plaka = i.plaka
      LEFT JOIN oyun.bulmaca_kelime bk ON bk.bulmaca_id = b.id AND bk.rol = 'izgara'
      GROUP BY i.plaka ORDER BY i.plaka""").fetchall()


def sozlukte_olmayan_izgara_kelimeleri(c, limit=50):
    """Izgarada geçen ama sözlükte olmayan kelimeler (bonus kabulünde tutarsızlık adayı)."""
    return c.execute("SELECT kelime, izgarada, il_sayisi FROM oyun.kelime_kullanimi WHERE NOT sozlukte AND izgarada > 0 "
                     'ORDER BY izgarada DESC, kelime LIMIT %s', (limit,)).fetchall()
