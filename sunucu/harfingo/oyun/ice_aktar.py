"""Oyun içeriğini veritabanına aktarır. Kaynak dosyası değişmediyse hiçbir şey yapmaz (özet oyun.kaynak_durumu'nda).

  * Bulmaca kimliğine göre eklenir/güncellenir; satırı değişen bulmacanın kelime bağları yeniden kurulur.
  * Tabandan çıkan bulmaca silinmez, aktif=false olur. Üretilen bulmacalar tarihçe olarak hep kalır
    (gunluk.json yalnızca il başına en son seti tuttuğu için geçmiş günleri artık veritabanı saklar).
"""
import hashlib

from psycopg.types.json import Jsonb

from . import kaynak as kyn


def _ozet(yol):
    try:
        return hashlib.sha256(open(yol, 'rb').read()).hexdigest()[:16]
    except OSError:
        return None


def _kelime_kimlikleri(c, kelimeler):
    kelimeler = sorted(set(kelimeler))
    if kelimeler:
        c.cursor().executemany('INSERT INTO oyun.kelime (kelime, uzunluk) VALUES (%s, %s) ON CONFLICT (kelime) DO NOTHING',
                               [(k, len(k)) for k in kelimeler])
    return {r['kelime']: r['id'] for r in c.execute('SELECT id, kelime FROM oyun.kelime WHERE kelime = ANY(%s)', (kelimeler,))}


def _bulmacalari_yaz(c, liste, oz):
    if not liste:
        return set()
    kid = _kelime_kimlikleri(c, [k[0] for b in liste for k in b.kelimeler()] + [b.tohum for b in liste if b.tohum])
    mevcut = {r['kimlik']: r for r in c.execute('SELECT id, kimlik, veri, aktif, bolum_sira FROM oyun.bulmaca WHERE kimlik = ANY(%s)',
                                                ([b.kimlik for b in liste],))}
    yeniden_bagla = []
    for b in liste:
        alan = (b.tur, b.kaynak, b.il, b.grup, b.sira, b.bolum_sira, b.gecerli_gun, b.harfler, b.harf_anahtari,
                int(b.satir[1]), int(b.satir[2]), kid.get(b.tohum), Jsonb(b.satir))
        m = mevcut.get(b.kimlik)
        if m is None:
            bid = c.execute('INSERT INTO oyun.bulmaca (tur, kaynak, il_plaka, grup, sira, bolum_sira, gecerli_gun, harfler, '
                            'harf_anahtari, genislik, yukseklik, tohum_id, veri, kimlik) VALUES '
                            '(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id', alan + (b.kimlik,)).fetchone()['id']
            oz['yeni'] += 1; yeniden_bagla.append((bid, b))
        elif m['veri'] != b.satir or not m['aktif'] or m['bolum_sira'] != b.bolum_sira:
            c.execute('UPDATE oyun.bulmaca SET (tur, kaynak, il_plaka, grup, sira, bolum_sira, gecerli_gun, harfler, harf_anahtari, '
                      'genislik, yukseklik, tohum_id, veri, aktif, guncellendi) = (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true,now()) '
                      'WHERE id = %s', alan + (m['id'],))
            oz['degisen'] += 1
            if m['veri'] != b.satir:
                yeniden_bagla.append((m['id'], b))
    if yeniden_bagla:
        c.execute('DELETE FROM oyun.bulmaca_kelime WHERE bulmaca_id = ANY(%s)', ([i for i, _ in yeniden_bagla],))
        c.cursor().executemany('INSERT INTO oyun.bulmaca_kelime (bulmaca_id, kelime_id, rol, sira, x, y, dikey) '
                               'VALUES (%s,%s,%s,%s,%s,%s,%s)',
                               [(i, kid[k], rol, s, x, y, d) for i, b in yeniden_bagla for k, rol, s, x, y, d in b.kelimeler()])
    return {b.kimlik for b in liste}


def aktar(c, taban_yolu=None, uretilen_yolu=None, iller_yolu=None, zorla=False):
    """Bağlantı işlem içinde olmalı. Özet sözlüğü döndürür."""
    taban_yolu = taban_yolu or kyn.taban_yolu(); uretilen_yolu = uretilen_yolu or kyn.uretilen_yolu()
    oz = {'taban': 'aynı', 'uretilen': 'aynı', 'yeni': 0, 'degisen': 0, 'pasif': 0}
    onceki = {r['ad']: r['ozet'] for r in c.execute('SELECT ad, ozet FROM oyun.kaynak_durumu')}
    iller = kyn.oku_json(iller_yolu or kyn.iller_yolu(), {})
    if iller and not c.execute('SELECT 1 FROM oyun.il LIMIT 1').fetchone():
        c.cursor().executemany('INSERT INTO oyun.il (plaka, ad) VALUES (%s, %s) ON CONFLICT (plaka) DO UPDATE SET ad = EXCLUDED.ad',
                               [(int(p), a) for p, a in iller.items()])
    t_oz = _ozet(taban_yolu)
    if t_oz and (zorla or onceki.get('taban') != t_oz):
        doc = kyn.oku_json(taban_yolu)
        if not isinstance(doc, dict) or not all(k in doc for k in kyn.GOVDE):
            raise ValueError(f'taban içerik okunamadı: {taban_yolu}')
        gorulen = _bulmacalari_yaz(c, kyn.taban_bulmacalari(doc), oz)
        oz['pasif'] = c.execute("UPDATE oyun.bulmaca SET aktif = false, guncellendi = now() WHERE kaynak = 'taban' AND aktif "
                                'AND NOT (kimlik = ANY(%s))', (list(gorulen),)).rowcount
        kid = _kelime_kimlikleri(c, doc['dictionary'])
        c.execute('UPDATE oyun.kelime SET sozlukte = false, sozluk_sira = NULL WHERE sozlukte')
        c.cursor().executemany('UPDATE oyun.kelime SET sozlukte = true, sozluk_sira = %s WHERE id = %s',
                               [(i, kid[k]) for i, k in enumerate(doc['dictionary'])])
        c.execute('DELETE FROM oyun.havuz')
        for ad in kyn.HAVUZLAR:
            if isinstance(doc.get(ad), list):
                hk = _kelime_kimlikleri(c, doc[ad])
                c.cursor().executemany('INSERT INTO oyun.havuz (ad, sira, kelime_id) VALUES (%s, %s, %s)',
                                       [(ad, i, hk[k]) for i, k in enumerate(doc[ad])])
        c.execute('INSERT INTO oyun.kaynak_durumu (ad, ozet) VALUES (%s, %s) ON CONFLICT (ad) DO UPDATE SET ozet = EXCLUDED.ozet, an = now()',
                  ('taban', t_oz))
        oz['taban'] = f'aktarıldı ({len(gorulen)} bulmaca, {len(doc["dictionary"])} kelime)'
    u_oz = _ozet(uretilen_yolu)
    if u_oz and (zorla or onceki.get('uretilen') != u_oz):
        liste = kyn.uretilen_bulmacalar(kyn.oku_json(uretilen_yolu, {}))
        _bulmacalari_yaz(c, liste, oz)
        c.execute('INSERT INTO oyun.kaynak_durumu (ad, ozet) VALUES (%s, %s) ON CONFLICT (ad) DO UPDATE SET ozet = EXCLUDED.ozet, an = now()',
                  ('uretilen', u_oz))
        oz['uretilen'] = f'aktarıldı ({len(liste)} bulmaca)'
    return oz
