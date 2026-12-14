"""Etkileşim sorguları: ilk bilenler, haftanın şampiyonları, seriler. Hepsi veritabanından; Instagram'a gitmez."""
from datetime import datetime, timedelta

from .. import ayar

# Bir bulmacanın "günü": BUL BAKALIM / Günün Sorusu için gönderinin yayın günü, story sorusu için paylaşım günü.
_GUN = """
WITH bulmaca_gunu AS (
  SELECT b.id, b.seri, b.no,
         coalesce((SELECT min(m.yayin_an AT TIME ZONE 'Europe/Istanbul')::date FROM ig.medya m WHERE m.bulmaca_id = b.id),
                  (SELECT min(p.tarih) FROM ig.paylasim p WHERE p.bulmaca_id = b.id AND NOT p.iptal)) AS gun
  FROM ig.bulmaca b)
"""


def ilk_bilenler(c, gun, en_fazla=3):
    """[(etiket, kullanıcı)] — önce BUL BAKALIM (numara sırasıyla), sonra story sorusu, sonra Günün Sorusu."""
    r = c.execute(_GUN + """
      SELECT g.seri, g.no, x.kullanici_adi FROM bulmaca_gunu g
      JOIN ig.dogru_bilen x ON x.bulmaca_id = g.id AND x.sira = 1
      WHERE g.gun = %s
      ORDER BY CASE g.seri WHEN 'bul_bakalim' THEN 0 WHEN 'story_sorusu' THEN 1 ELSE 2 END, g.no NULLS FIRST, x.ilk_an
    """, (gun,)).fetchall()
    etiket = {'bul_bakalim': 'BUL BAKALIM #{no}', 'story_sorusu': 'Story sorusu', 'gunun_sorusu': 'Günün Sorusu {no}'}
    return [(etiket[x['seri']].format(no=x['no']), x['kullanici_adi']) for x in r][:en_fazla]


def gun_istatistigi(c, gun):
    """O günün bulmacalarında farklı deneyen ve bilen kişi sayısı."""
    return c.execute(_GUN + """
      SELECT count(DISTINCT d.kullanici_id) FILTER (WHERE d.sonuc <> 'diger') AS deneyen,
             count(DISTINCT d.kullanici_id) FILTER (WHERE d.sonuc = 'dogru') AS bilen
      FROM bulmaca_gunu g JOIN ig.deneme d ON d.bulmaca_id = g.id WHERE g.gun = %s""", (gun,)).fetchone()


def sampiyonlar(c, simdi=None, gun_sayisi=7, en_fazla=3):
    """Son N gün: her doğru bilinen bulmaca 1 puan, ilk bilen +2. [(kullanıcı, puan, doğru sayısı)]"""
    simdi = simdi or datetime.now(ayar.TR)
    bas = (simdi - timedelta(days=gun_sayisi, hours=12))
    return [(r['kullanici_adi'], r['puan'], r['dogru']) for r in c.execute(_GUN + """
      SELECT x.kullanici_adi, count(*) AS dogru, count(*) + 2 * count(*) FILTER (WHERE x.sira = 1) AS puan, min(x.ilk_an) AS ilk
      FROM ig.dogru_bilen x JOIN bulmaca_gunu g ON g.id = x.bulmaca_id
      WHERE g.gun >= %s::date
      GROUP BY x.kullanici_adi ORDER BY puan DESC, dogru DESC, ilk LIMIT %s""",
        (bas.astimezone(ayar.TR).date(), en_fazla)).fetchall()]


def seri(c, kullanici_adi, bugun=None):
    """Kullanıcının bugüne (ya da en son doğru gününe) kadar üst üste doğru bildiği gün sayısı."""
    r = c.execute(_GUN + """
      , gunler AS (SELECT DISTINCT g.gun FROM ig.dogru_bilen x JOIN bulmaca_gunu g ON g.id = x.bulmaca_id
                   WHERE x.kullanici_adi = %s AND g.gun <= %s),
      adalar AS (SELECT gun, gun - (row_number() OVER (ORDER BY gun))::int AS ada FROM gunler)
      SELECT count(*) AS n FROM adalar WHERE ada = (SELECT ada FROM adalar ORDER BY gun DESC LIMIT 1)""",
        (kullanici_adi.lower(), bugun or datetime.now(ayar.TR).date())).fetchone()
    return r['n'] if r else 0


def format_performansi(c, gun_sayisi=28):
    """BUL BAKALIM formatlarına ve Günün Sorusu'na göre ortalama yorum/beğeni/kaydetme/paylaşım/izlenme (son metrikler)."""
    return c.execute("""
      SELECT CASE WHEN b.seri = 'bul_bakalim' THEN b.format ELSE b.seri END AS grup, count(*) AS adet,
             round(avg(s.yorum), 1) AS yorum, round(avg(s.begeni), 1) AS begeni, round(avg(s.kaydetme), 1) AS kaydetme,
             round(avg(s.paylasim), 1) AS paylasim, round(avg(s.izlenme), 0) AS izlenme
      FROM ig.medya_son_metrik s JOIN ig.bulmaca b ON b.id = s.bulmaca_id
      WHERE s.yayin_an > now() - make_interval(days => %s)
      GROUP BY 1 ORDER BY yorum DESC NULLS LAST""", (gun_sayisi,)).fetchall()
