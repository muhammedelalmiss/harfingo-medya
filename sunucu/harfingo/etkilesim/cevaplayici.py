"""Yorumlara otomatik cevap — eski tools/ig_oto.yorum_turu kurallarının veritabanı sürümü.

Kurallar (eskisiyle aynı):
  * Son 3 günün gönderileri; kişi başına bir gönderide en fazla bir cevap; kendi yorumlarımıza ve bağlantılı yorumlara yok.
  * Günün Sorusu: ilk doğruya özel tebrik, sonraki doğrulara tebrik; 3+ gün üst üste bilen seri tebriği alır (ilk bilen hariç).
    Yanlış tahmine ipucu yalnızca cevap story'si (ertesi sabah 09:00) çıkana kadar; çok yakın → "yazımına bak".
  * BUL BAKALIM: doğruya ✅ (cevabı söylemeden), ilk bilene özel; yanlış tahmine ipucu 24 saat. Aynı gün story sorusunun
    cevabını içeren yorum (ana cevabı içermiyorsa) story tebriği alır; günün ilk story bileni ayrıca.
  * Bulmacasız gönderi: dönüşümlü teşekkür. Tur başına en fazla 25 cevap.
Mesaj kalıpları tek kaynaktan, tools/ig_oto.py'den alınır. Kalıp seçimi deterministiktir (yorum kimliğinin özeti).
Gölge modda karar yalnızca ig.cevap'a yazılır; Instagram'a hiçbir şey gitmez.
"""
import hashlib
import sys
import time
from datetime import datetime, timedelta, timezone

from .. import ayar, metin
from . import sorgular


def _kaliplar():
    """Mesaj kalıpları: tools/ig_oto.py (tek kaynak). İlk kullanımda yüklenir."""
    yol = str(ayar.REPO / 'sunucu' / 'tools')
    if yol not in sys.path:
        sys.path.insert(0, yol)
    import ig_oto
    return ig_oto


def _sec(liste, anahtar):
    return liste[int(hashlib.sha256(anahtar.encode()).hexdigest(), 16) % len(liste)]


def _cevap_story_cikti_mi(yayin_an, simdi):
    yerel = yayin_an.astimezone(ayar.TR)
    return simdi >= (yerel + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)


def _gecerli_mi(c, r):
    """Katılım şartı (ig_kosul): 15.12.2026+ gönderide kişinin bu gönderide arkadaş etiketlediği bir yorumu var mı."""
    if r['yayin_an'] < datetime(2026, 12, 15, tzinfo=ayar.TR):
        return True
    return bool(c.execute(
        "SELECT 1 FROM ig.yorum e JOIN ig.kullanici k ON k.id = e.kullanici_id "
        "WHERE e.medya_ig_id = %s AND k.kullanici_adi = %s AND ig.etiketli(e.metin, k.kullanici_adi) LIMIT 1",
        (r['medya_ig_id'], r['u'])).fetchone())


def kararlar(c, mod, simdi=None, en_fazla=25):
    """Cevap bekleyen yorumlar için [(yorum_id, kullanıcı, kategori, mesaj)] — 'atla' kararları dahil (mesaj None)."""
    simdi = simdi or datetime.now(timezone.utc)
    K = _kaliplar()
    yorumlar = c.execute("""
      SELECT y.ig_id, y.metin, y.an, y.medya_ig_id, k.kullanici_adi AS u, m.yayin_an, m.bulmaca_id,
             b.seri, b.cevap_sade, b.ipucu
      FROM ig.yorum y JOIN ig.medya m ON m.ig_id = y.medya_ig_id JOIN ig.kullanici k ON k.id = y.kullanici_id
      LEFT JOIN ig.bulmaca b ON b.id = m.bulmaca_id
      WHERE NOT y.bizden AND m.yayin_an > %s
        AND NOT EXISTS (SELECT 1 FROM ig.cevap x WHERE x.yorum_ig_id = y.ig_id AND x.mod = %s)
      ORDER BY y.an""", (simdi - timedelta(days=3), mod)).fetchall()
    # bu modda bu gönderide zaten cevap verilmiş kişiler
    verilen = {(r['medya_ig_id'], r['u']) for r in c.execute(
        "SELECT y.medya_ig_id, k.kullanici_adi AS u FROM ig.cevap x JOIN ig.yorum y ON y.ig_id = x.yorum_ig_id "
        "JOIN ig.kullanici k ON k.id = y.kullanici_id WHERE x.mod = %s AND x.durum IN ('golge', 'gonderildi')", (mod,))}
    out, story_cache = [], {}
    for r in yorumlar:
        if sum(1 for x in out if x[3]) >= en_fazla:
            break
        u, yazi = r['u'], r['metin'] or ''
        if (r['medya_ig_id'], u) in verilen:
            continue
        if 'http' in yazi.lower() or 'www.' in yazi.lower():
            out.append((r['ig_id'], u, 'atla_link', None)); continue
        gun = r['yayin_an'].astimezone(ayar.TR).date()
        ipucu = r['ipucu'] or ''
        if r['bulmaca_id'] is None:
            kat, msg = 'genel', _sec(K.S_GENEL, r['ig_id'])
        else:
            bb = r['seri'] == 'bul_bakalim'
            sonuc = c.execute('SELECT sonuc FROM ig.deneme WHERE yorum_ig_id = %s AND bulmaca_id = %s',
                              (r['ig_id'], r['bulmaca_id'])).fetchone()
            sonuc = sonuc['sonuc'] if sonuc else 'diger'
            st = None
            if bb:
                if gun not in story_cache:
                    story_cache[gun] = c.execute(
                        "SELECT b.id FROM ig.paylasim p JOIN ig.bulmaca b ON b.id = p.bulmaca_id "
                        "WHERE p.tarih = %s AND p.rol = 'story_sorusu' AND NOT p.iptal LIMIT 1", (gun,)).fetchone()
                st = story_cache[gun]
            st_dogru = st and sonuc != 'dogru' and c.execute(
                "SELECT 1 FROM ig.deneme WHERE yorum_ig_id = %s AND bulmaca_id = %s AND sonuc = 'dogru'", (r['ig_id'], st['id'])).fetchone()
            if st_dogru and not _gecerli_mi(c, r):
                kat, msg = 'bb_etiket', K.S_BB_ETIKET
            elif st_dogru:
                ilk = c.execute("SELECT kullanici_adi FROM ig.dogru_bilen WHERE bulmaca_id = %s AND sira = 1", (st['id'],)).fetchone()
                kat, msg = ('st_ilk', K.S_ST_ILK) if ilk and ilk['kullanici_adi'] == u else ('st_dogru', _sec(K.S_ST_DOGRU, r['ig_id']))
            elif sonuc == 'dogru' and not _gecerli_mi(c, r):
                # katılım şartı: doğru ama aynı gönderide arkadaş etiketi yok → geçersiz, hatırlat
                kat, msg = ('bb_etiket', K.S_BB_ETIKET) if bb else ('etiket', K.S_ETIKET)
            elif sonuc == 'dogru':
                ilk = c.execute("SELECT kullanici_adi FROM ig.dogru_bilen WHERE bulmaca_id = %s AND sira = 1 "
                                'ORDER BY ilk_an LIMIT 1', (r['bulmaca_id'],)).fetchone()
                ilk_mi = bool(ilk) and ilk['kullanici_adi'] == u
                n_seri = sorgular.seri(c, u, gun)
                if not ilk_mi and n_seri >= 3:
                    kat, msg = 'seri', K.S_SERI.replace('{n}', str(n_seri))
                elif bb:
                    kat, msg = ('bb_ilk', K.S_BB_ILK) if ilk_mi else ('bb_dogru', _sec(K.S_BB_DOGRU, r['ig_id']))
                else:
                    kat, msg = ('ilk', K.S_ILK) if ilk_mi else ('dogru', _sec(K.S_DOGRU, r['ig_id']))
            elif sonuc in ('yakin', 'yanlis'):
                gecti = (simdi - r['yayin_an'] > timedelta(hours=24)) if bb else _cevap_story_cikti_mi(r['yayin_an'], simdi)
                if gecti:
                    out.append((r['ig_id'], u, 'atla_sure', None)); continue
                if sonuc == 'yakin':
                    kat, msg = 'yakin', K.S_YAKIN
                else:
                    kat, msg = ('bb_yanlis', _sec(K.S_BB_YANLIS, r['ig_id'])) if bb else ('yanlis', _sec(K.S_YANLIS, r['ig_id']))
            else:
                kat, msg = 'soru_diger', K.S_SORU_DIGER
        out.append((r['ig_id'], u, kat, msg.format(u=u, ipucu=ipucu)))
        verilen.add((r['medya_ig_id'], u))
    return out


def uygula(c, ig, mod='golge', simdi=None, en_fazla=25, bekle=3.0):
    """Kararları verir; canlıda cevaplar, gölgede yalnızca kaydeder. {kategori: sayı} döndürür."""
    say = {}
    for yid, u, kat, msg in kararlar(c, mod, simdi, en_fazla):
        durum, hata = ('atlandi' if msg is None else 'golge'), None
        if msg is not None and mod == 'canli':
            try:
                ig.post(f'{yid}/replies', message=msg); durum = 'gonderildi'
                time.sleep(bekle)
            except Exception as e:
                hata = str(e)[:300]; durum = 'hata'
                if '#4' in hata or 'limit' in hata.lower():
                    c.rollback(); break   # hız sınırı: bu yorum sonraki turda yeniden denenir
        c.execute('INSERT INTO ig.cevap (yorum_ig_id, mod, kategori, mesaj, durum, hata) VALUES (%s,%s,%s,%s,%s,%s) '
                  'ON CONFLICT DO NOTHING', (yid, mod, kat, msg, durum, hata))
        c.commit()
        say[kat] = say.get(kat, 0) + 1
    return say
