"""İçerik paketini veritabanına yazar (idempotent: aynı paketi tekrar aktarmak hiçbir şeyi değiştirmez).

Kurallar
  * Bulmaca kaynağına (gun8/gun.json#reel1) göre eklenir/güncellenir. Aynı (seri, no) başka bir kaynağa
    taşınmışsa kayıt taşınır; pakette iki dosyada aynı numara varsa uyarı verilir ve ikincisi alınmaz.
  * Paylaşım (tarih, saat, medya) anahtarıyla eklenir/güncellenir. Paketten çıkan gelecek paylaşımlar iptal edilir;
    geçmiş paylaşımlara dokunulmaz.
  * İçeriği (açıklama, alt metin, dosya) değişen paylaşımın günü için Telegram onayı yeniden gerekir
    (planın özeti değişeceği için bu zaten pakette görünür).
"""
from datetime import datetime

from psycopg.types.json import Jsonb

from .. import ayar
from . import paket as pkt


def _bulmaca_yaz(c, b):
    """Kaynağa göre bul; yoksa aynı (seri, no) başka dosyaya taşınmış olabilir. Eklenen/güncellenen kimliği döndürür."""
    r = c.execute('SELECT id FROM ig.bulmaca WHERE kaynak = %s', (b.kaynak,)).fetchone()
    if r is None and b.no is not None:
        r = c.execute('SELECT id FROM ig.bulmaca WHERE seri = %s AND no = %s', (b.seri, b.no)).fetchone()
    alanlar = (b.seri, b.format, b.no, b.cevap, b.cevap_sade, b.ipucu, b.il_plaka, b.baslik, Jsonb(b.veri), b.kaynak)
    if r is None:
        return c.execute('INSERT INTO ig.bulmaca (seri, format, no, cevap, cevap_sade, ipucu, il_plaka, baslik, veri, kaynak) '
                         'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id', alanlar).fetchone()['id']
    c.execute('UPDATE ig.bulmaca SET (seri, format, no, cevap, cevap_sade, ipucu, il_plaka, baslik, veri, kaynak, guncellendi) '
              '= (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now()) WHERE id = %s AND '
              '(seri, format, no, cevap, cevap_sade, ipucu, il_plaka, baslik, veri, kaynak) IS DISTINCT FROM '
              '(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', alanlar + (r['id'],) + alanlar)
    return r['id']


def aktar(c, paket, simdi=None):
    """Paketi açık bir bağlantıya (işlem içinde) yazar. Özet sözlüğü döndürür."""
    simdi = simdi or datetime.now(ayar.TR)
    ozet = {'bulmaca': 0, 'paylasim_yeni': 0, 'paylasim_degisen': 0, 'paylasim_iptal': 0, 'onay': 0,
            'uyarilar': list(paket.uyarilar)}
    kimlik, numaralar = {}, {}
    for b in paket.bulmacalar:
        if b.no is not None:
            if (b.seri, b.no) in numaralar:   # aynı numara pakette iki dosyada: ilkini al
                ozet['uyarilar'].append(f'{b.seri} #{b.no} iki yerde: {numaralar[b.seri, b.no]} ve {b.kaynak} — ikincisi alınmadı')
                continue
            numaralar[b.seri, b.no] = b.kaynak
        try:
            with c.transaction():
                kimlik[b.kaynak] = _bulmaca_yaz(c, b)
            ozet['bulmaca'] += 1
        except Exception as e:  # ör. yeniden numaralandırmada başka kayıtla çakışma — bu kayıt atlanır, aktarım sürer
            ozet['uyarilar'].append(f'{b.kaynak} yazılamadı: {str(e).splitlines()[0][:150]}')
    anahtarlar = set()
    for p in paket.paylasimlar:
        an = datetime.combine(p.tarih, p.saat, tzinfo=ayar.TR)
        bid = kimlik.get(p.bulmaca_kaynak)
        r = c.execute('SELECT id, icerik_hash, iptal FROM ig.paylasim WHERE tarih=%s AND saat=%s AND medya_yolu=%s',
                      (p.tarih, p.saat, p.medya_yolu)).fetchone()
        if r is None:
            c.execute('INSERT INTO ig.paylasim (tarih, saat, planlanan_an, tur, rol, medya_yolu, alt_metin, aciklama, bulmaca_id, '
                      'icerik_hash, kaynak) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                      (p.tarih, p.saat, an, p.tur, p.rol, p.medya_yolu, p.alt_metin, p.aciklama, bid, p.icerik_hash, p.kaynak))
            ozet['paylasim_yeni'] += 1
        elif r['icerik_hash'] != p.icerik_hash or r['iptal']:
            c.execute('UPDATE ig.paylasim SET tur=%s, rol=%s, alt_metin=%s, aciklama=%s, bulmaca_id=%s, icerik_hash=%s, '
                      'kaynak=%s, iptal=false, guncellendi=now() WHERE id=%s',
                      (p.tur, p.rol, p.alt_metin, p.aciklama, bid, p.icerik_hash, p.kaynak, r['id']))
            ozet['paylasim_degisen'] += 1
        anahtarlar.add((p.tarih, p.saat, p.medya_yolu))
    # paketten çıkarılan gelecek paylaşımlar
    for r in c.execute('SELECT id, tarih, saat, medya_yolu FROM ig.paylasim WHERE NOT iptal AND planlanan_an > %s',
                       (simdi,)).fetchall():
        if (r['tarih'], r['saat'], r['medya_yolu']) not in anahtarlar:
            c.execute('UPDATE ig.paylasim SET iptal=true, guncellendi=now() WHERE id=%s', (r['id'],))
            ozet['paylasim_iptal'] += 1
    for o in paket.onaylar:
        c.execute('INSERT INTO ig.onay (tarih, kaynak, plan_hash, gecerli) VALUES (%s,%s,%s,%s) '
                  'ON CONFLICT (tarih) DO UPDATE SET kaynak=EXCLUDED.kaynak, plan_hash=EXCLUDED.plan_hash, '
                  'gecerli=EXCLUDED.gecerli, guncellendi=now() '
                  'WHERE (ig.onay.kaynak, ig.onay.plan_hash, ig.onay.gecerli) IS DISTINCT FROM '
                  '(EXCLUDED.kaynak, EXCLUDED.plan_hash, EXCLUDED.gecerli)',
                  (o.tarih, o.kaynak, o.plan_hash, o.gecerli))
        ozet['onay'] += 1
    return ozet


def depodan(c, repo=None, bot_onay_yolu=None, simdi=None):
    import json
    bot = {}
    yol = bot_onay_yolu or ayar.bot_onay_dosyasi()
    if yol:
        try:
            bot = json.loads(open(yol, encoding='utf-8').read())
        except (OSError, ValueError):
            bot = {}
    return aktar(c, pkt.oku(repo or ayar.REPO, bot), simdi)
