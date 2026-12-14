"""Yorumları bulmacalara göre değerlendirir → ig.deneme. Saf kurallar + tek SQL yazımı; tekrar çalıştırmak güvenlidir.

  * Gönderinin kendi bulmacası (Günün Sorusu / BUL BAKALIM): dogru / yakin / yanlis / diger.
  * BUL BAKALIM gönderisine yazılan yorum, aynı gün (TR) paylaşılan story sorusunun cevabını içeriyorsa
    story bulmacasına 'dogru' olarak da yazılır (ana cevabı içermiyorsa).
"""
from .. import ayar, metin


def siniflandir(yazi, hedef_sade):
    s = metin.sade(yazi)
    if hedef_sade and hedef_sade in s:
        return 'dogru'
    if metin.tahmin_mi(yazi):
        return 'yakin' if metin.yakin_mi(s, hedef_sade) else 'yanlis'
    return 'diger'


def story_bulmacasi(c, tarih):
    r = c.execute("SELECT b.id, b.cevap_sade FROM ig.paylasim p JOIN ig.bulmaca b ON b.id = p.bulmaca_id "
                  "WHERE p.tarih = %s AND p.rol = 'story_sorusu' AND NOT p.iptal ORDER BY p.saat LIMIT 1", (tarih,)).fetchone()
    return r


def degerlendir(c):
    """Henüz değerlendirilmemiş yorumları işler; yazılan deneme sayısını döndürür."""
    satirlar = c.execute(
        'SELECT y.ig_id, y.metin, y.an, y.kullanici_id, m.yayin_an, b.id AS bulmaca_id, b.seri, b.cevap_sade '
        'FROM ig.yorum y JOIN ig.medya m ON m.ig_id = y.medya_ig_id JOIN ig.bulmaca b ON b.id = m.bulmaca_id '
        'WHERE NOT y.bizden AND y.kullanici_id IS NOT NULL '
        'AND NOT EXISTS (SELECT 1 FROM ig.deneme d WHERE d.yorum_ig_id = y.ig_id AND d.bulmaca_id = b.id)').fetchall()
    n = 0; story = {}
    for r in satirlar:
        sonuc = siniflandir(r['metin'], r['cevap_sade'])
        c.execute('INSERT INTO ig.deneme (yorum_ig_id, bulmaca_id, sonuc, kullanici_id, an) VALUES (%s,%s,%s,%s,%s) '
                  'ON CONFLICT DO NOTHING', (r['ig_id'], r['bulmaca_id'], sonuc, r['kullanici_id'], r['an']))
        n += 1
        if r['seri'] == 'bul_bakalim' and sonuc != 'dogru':
            tarih = r['yayin_an'].astimezone(ayar.TR).date()
            if tarih not in story:
                story[tarih] = story_bulmacasi(c, tarih)
            st = story[tarih]
            if st and st['cevap_sade'] and st['cevap_sade'] in metin.sade(r['metin']):
                c.execute("INSERT INTO ig.deneme (yorum_ig_id, bulmaca_id, sonuc, kullanici_id, an) VALUES (%s,%s,'dogru',%s,%s) "
                          'ON CONFLICT DO NOTHING', (r['ig_id'], st['id'], r['kullanici_id'], r['an']))
                n += 1
    c.commit()
    return n
