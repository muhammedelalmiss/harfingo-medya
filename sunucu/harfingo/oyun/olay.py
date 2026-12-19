"""Bölüm olaylarını doğrulayıp veritabanına yazar (içerik servisinin /v1/oyun/olay ucu çağırır) ve zor bölümleri bulur."""
import re

_UID = re.compile(r'^[A-Za-z0-9]{10,128}$')
_BOLUM = re.compile(r'^\d{1,2}\.\d{1,2}\.\d{1,3}$')
_HARF = re.compile(r'^[A-ZÇĞİÖŞÜ]{2,16}$')
EN_FAZLA = 50


def _sayi(v, ust):
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= ust else None


def dogrula(govde):
    """İstek gövdesi → (uid, sürüm, [satır]) ya da ValueError. Bozuk tek tek olaylar atlanır."""
    if not isinstance(govde, dict):
        raise ValueError('gövde')
    uid = str(govde.get('uid', ''))
    if not _UID.match(uid):
        raise ValueError('uid')
    surum = str(govde.get('surum', ''))[:24]
    olaylar = govde.get('olaylar')
    if not isinstance(olaylar, list) or not olaylar:
        raise ValueError('olaylar')
    out = []
    for o in olaylar[:EN_FAZLA]:
        if not isinstance(o, dict) or o.get('olay') not in ('basla', 'bitir', 'birak') or o.get('tur') not in ('seviye', 'gunun_sehri', 'kelime_tahmin', 'bil_bakalim'):
            continue
        harfler = str(o.get('harfler', ''))
        if not _HARF.match(harfler):
            continue
        bolum = str(o.get('bolum') or '')
        if o['tur'] == 'seviye' and not _BOLUM.match(bolum):
            continue
        out.append((uid, o['olay'], o['tur'], bolum or None, ''.join(sorted(harfler)), _sayi(o.get('plaka'), 81),
                    _sayi(o.get('asama'), 2), _sayi(o.get('sure'), 86400), _sayi(o.get('ipucu'), 1000),
                    _sayi(o.get('yanlis'), 10000), _sayi(o.get('bulunan'), 100), _sayi(o.get('toplam'), 100),
                    _sayi(o.get('bonus'), 1000), o.get('devam') is True, surum))
    return uid, surum, out


def yaz(c, satirlar):
    if satirlar:
        c.cursor().executemany(
            'INSERT INTO oyun.bolum_olay (uid, olay, tur, bolum, harf_anahtari, plaka, asama, sure_sn, ipucu, yanlis, bulunan, '
            'toplam, bonus, devam, surum) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', satirlar)
    return len(satirlar)


def zor_bolumler(c, gun_sayisi=28, en_az_baslayan=5, limit=5):
    """Son N günde en az K kişinin başladığı bulmacalar arasında bitirme oranı en düşük olanlar."""
    return c.execute("""
      WITH s AS (
        SELECT o.tur, coalesce(o.bolum, '') AS bolum, o.harf_anahtari, max(o.plaka) AS plaka,
               count(DISTINCT o.uid) FILTER (WHERE o.olay = 'basla') AS baslayan,
               count(DISTINCT o.uid) FILTER (WHERE o.olay = 'bitir') AS bitiren,
               percentile_cont(0.5) WITHIN GROUP (ORDER BY o.sure_sn) FILTER (WHERE o.olay = 'bitir') AS medyan_sure_sn,
               round(avg(o.ipucu) FILTER (WHERE o.olay = 'bitir'), 1) AS ort_ipucu
        FROM oyun.bolum_olay o WHERE o.an > now() - make_interval(days => %s)
        GROUP BY 1, 2, 3)
      SELECT s.*, round(s.bitiren::numeric / nullif(s.baslayan, 0), 2) AS bitirme_orani, i.ad AS il_ad
      FROM s LEFT JOIN oyun.il i ON i.plaka = s.plaka
      WHERE s.baslayan >= %s
      ORDER BY bitirme_orani NULLS FIRST, s.medyan_sure_sn DESC NULLS LAST LIMIT %s""",
                     (gun_sayisi, en_az_baslayan, limit)).fetchall()
