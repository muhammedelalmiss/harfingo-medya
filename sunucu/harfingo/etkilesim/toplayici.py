"""Instagram'daki gönderileri, yorumları ve metrikleri veritabanına toplar (yalnızca okuma; Instagram'a hiçbir şey yazmaz).

Hız sınırına saygı: yorumlar yalnızca yorum sayısı değişen (ya da hiç çekilmemiş) son 7 günün gönderileri için,
metrikler en fazla saatte bir ve yalnızca son 14 günün gönderileri için çekilir.
"""
from datetime import datetime, timedelta, timezone

from .. import ayar, metin


def _an(s):
    return datetime.fromisoformat(s.replace('+0000', '+00:00'))


def _kullanici(c, ad):
    ad = (ad or '').strip().lower()
    if not ad:
        return None
    return c.execute('INSERT INTO ig.kullanici (kullanici_adi) VALUES (%s) ON CONFLICT (kullanici_adi) '
                     'DO UPDATE SET kullanici_adi = EXCLUDED.kullanici_adi RETURNING id', (ad,)).fetchone()['id']


def _bulmaca_ve_paylasim(c, caption, yayin_an):
    k = metin.soru_anahtari(caption)
    if not k:
        return None, None
    b = c.execute('SELECT id FROM ig.bulmaca WHERE seri=%s AND no=%s', k).fetchone()
    if not b:
        return None, None
    p = c.execute('SELECT id FROM ig.paylasim WHERE bulmaca_id=%s AND NOT iptal ORDER BY abs(extract(epoch FROM planlanan_an - %s)) '
                  'LIMIT 1', (b['id'], yayin_an)).fetchone()
    return b['id'], p['id'] if p else None


def topla(c, ig, simdi=None, metrik=True, ben='harfingo'):
    """Bir toplama turu. Özet sözlüğü döndürür."""
    simdi = simdi or datetime.now(timezone.utc)
    oz = {'medya': 0, 'yorum_cekilen_medya': 0, 'yeni_yorum': 0, 'metrik': 0}
    saat = simdi.replace(minute=0, second=0, microsecond=0)
    metrik_zamani = metrik and not c.execute('SELECT 1 FROM ig.hesap_metrik WHERE an = %s', (saat,)).fetchone()
    if metrik_zamani:
        h = ig.hesap(); ben = (h.get('username') or ben).lower()
        c.execute('INSERT INTO ig.hesap_metrik (an, takipci, takip, medya_sayisi) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING',
                  (saat, h.get('followers_count'), h.get('follows_count'), h.get('media_count')))
    for g in ig.gonderiler(25):
        try:
            yayin = _an(g['timestamp'])
        except (KeyError, ValueError):
            continue
        cap = (g.get('caption') or '').split('\n')[0][:200]
        bid, pid = _bulmaca_ve_paylasim(c, cap, yayin)
        onceki = c.execute('SELECT yorum_sayisi, yorumlar_an FROM ig.medya WHERE ig_id=%s', (g['id'],)).fetchone()
        c.execute('INSERT INTO ig.medya (ig_id, tur, caption_ilk, permalink, yayin_an, bulmaca_id, paylasim_id, son_gorulme) '
                  'VALUES (%s,%s,%s,%s,%s,%s,%s,now()) ON CONFLICT (ig_id) DO UPDATE SET caption_ilk=EXCLUDED.caption_ilk, '
                  'permalink=EXCLUDED.permalink, bulmaca_id=EXCLUDED.bulmaca_id, paylasim_id=EXCLUDED.paylasim_id, son_gorulme=now()',
                  (g['id'], g.get('media_product_type'), cap, g.get('permalink'), yayin, bid, pid))
        oz['medya'] += 1
        sayi = g.get('comments_count') or 0
        if simdi - yayin <= timedelta(days=7) and sayi and (onceki is None or onceki['yorumlar_an'] is None
                                                             or onceki['yorum_sayisi'] != sayi):
            for y in ig.yorumlar(g['id']):
                try:
                    an = _an(y['timestamp'])
                except (KeyError, ValueError):
                    continue
                u = (y.get('username') or '').lower()
                r = c.execute('INSERT INTO ig.yorum (ig_id, medya_ig_id, kullanici_id, metin, an, bizden) VALUES (%s,%s,%s,%s,%s,%s) '
                              'ON CONFLICT (ig_id) DO NOTHING RETURNING ig_id',
                              (y['id'], g['id'], _kullanici(c, u), y.get('text') or '', an, u == ben)).fetchone()
                oz['yeni_yorum'] += bool(r)
            c.execute('UPDATE ig.medya SET yorum_sayisi=%s, yorumlar_an=now() WHERE ig_id=%s', (sayi, g['id']))
            oz['yorum_cekilen_medya'] += 1
        if metrik_zamani and simdi - yayin <= timedelta(days=14):
            try:
                i = ig.icgoru(g['id'])
            except Exception:
                i = {}
            c.execute('INSERT INTO ig.medya_metrik (ig_id, an, begeni, yorum, erisim, izlenme, kaydetme, paylasim, toplam_etkilesim) '
                      'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',
                      (g['id'], saat, g.get('like_count'), sayi, i.get('reach'), i.get('views'), i.get('saved'), i.get('shares'),
                       i.get('total_interactions')))
            oz['metrik'] += 1
        c.commit()
    oz['api_cagri'] = ig.cagri
    return oz
