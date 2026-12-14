"""Yayın motoru: saati gelen, onaylı paylaşımı seçer ve adaptöre verir. Durum ig.yayin_denemesi tablosundadır.

Kurallar (eski harfingo-igyayin ile aynı):
  * Paylaşım saatinden en fazla 90 dk sonrasına kadar denenir; daha geç kalırsa 'iptal (süresi geçti)'.
  * Yalnızca ig.onay'da geçerli onayı olan günler. Buffer'a devredilen günler sunucudan paylaşılmaz.
  * Yayınlanan asla tekrar denenmez. Canlı modda hata → 5 dk sonra tekrar (en fazla 3 deneme); media_publish
    aşamasındaki hata belirsizdir, tekrar denenmez.
  * Canlı modda tur başına bir paylaşım; gölge modda saati gelenlerin hepsi kaydedilir.
"""
from datetime import datetime, timedelta

from .. import ayar

GECIKME = timedelta(minutes=90)
TEKRAR = timedelta(minutes=5)


def _son(c, pid, mod):
    return c.execute('SELECT * FROM ig.yayin_denemesi WHERE paylasim_id=%s AND mod=%s ORDER BY an DESC, id DESC LIMIT 1',
                     (pid, mod)).fetchone()


def _yaz(c, pid, mod, durum, deneme=1, **k):
    c.execute('INSERT INTO ig.yayin_denemesi (paylasim_id, mod, durum, deneme, ig_medya_id, link, hata, neden) '
              'VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',
              (pid, mod, durum, deneme, k.get('ig_medya_id'), k.get('link'), k.get('hata'), k.get('neden')))


def adaylar(c, simdi):
    """Bugün saati gelmiş, iptal edilmemiş paylaşımlar ve günün onay durumu."""
    return c.execute('SELECT p.*, o.gecerli AS onayli, o.kaynak AS onay_kaynak FROM ig.paylasim p '
                     'LEFT JOIN ig.onay o ON o.tarih = p.tarih '
                     'WHERE NOT p.iptal AND p.tarih = %s AND p.planlanan_an <= %s ORDER BY p.planlanan_an, p.id',
                     ((simdi.astimezone(ayar.TR)).date(), simdi)).fetchall()


def tur(c, yayinci, simdi=None, bildir=print):
    """Bir tur çalıştırır; yapılan işlemlerin listesini döndürür. c: autocommit olmayan bağlantı (her adım kaydedilir)."""
    simdi = simdi or datetime.now(ayar.TR)
    mod = yayinci.mod; olan = []
    for p in adaylar(c, simdi):
        if p['onay_kaynak'] == 'buffer':
            continue   # Buffer'a devredilen gün: sunucu hiç dokunmaz
        son = _son(c, p['id'], mod)
        if son and son['durum'] in ('yayinda', 'golge', 'iptal', 'deneniyor'):
            continue
        if son and son['durum'] == 'hata' and simdi - son['an'] < TEKRAR:
            continue
        if simdi - p['planlanan_an'] > GECIKME:
            _yaz(c, p['id'], mod, 'iptal', neden='süresi geçti'); c.commit()
            olan.append((p, 'iptal')); continue
        if not p['onayli']:
            continue   # onaysız gün: süresi dolunca 'iptal' olur (yukarıda)
        deneme = (son['deneme'] + 1) if son else 1
        if deneme > 3:
            continue
        if mod == 'canli':
            _yaz(c, p['id'], mod, 'deneniyor', deneme); c.commit()
        ek = ''
        if p['rol'] == 'cevap_story':   # sabah story'si: dünün ilk bilenleri (bant canlıda görsele çizilir)
            from ..etkilesim import sorgular
            dun = p['tarih'] - timedelta(days=1)
            p = {**p, 'ilk_bilenler': sorgular.ilk_bilenler(c, dun), 'bilen': (sorgular.gun_istatistigi(c, dun) or {}).get('bilen', 0)}
            ek = ' · ilk bilenler: ' + (', '.join(f'{e} @{u}' for e, u in p['ilk_bilenler']) or 'yok')
        try:
            mid, link = yayinci.yayinla(p)
            _yaz(c, p['id'], mod, 'yayinda' if mod == 'canli' else 'golge', deneme, ig_medya_id=mid, link=link,
                 neden=None if mod == 'canli' else f'gölge: {simdi.astimezone(ayar.TR):%H:%M} turunda paylaşılırdı{ek}')
            c.commit(); olan.append((p, 'yayinda' if mod == 'canli' else 'golge'))
        except Exception as e:
            hata = str(e)[:300]
            tekrar = mod == 'canli' and 'media_publish' not in hata and 'işleyemedi' not in hata and deneme < 3
            _yaz(c, p['id'], mod, 'hata' if tekrar else 'iptal', deneme, hata=hata); c.commit()
            olan.append((p, 'hata')); bildir(f'⚠️ {mod} yayın {p["tarih"]} {p["saat"]:%H:%M} {p["tur"]}: {hata}')
        if mod == 'canli':
            break   # tur başına bir paylaşım
    return olan
