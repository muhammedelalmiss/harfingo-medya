"""Uçtan uca testler: gerçek depo içeriği + geçici PostgreSQL veritabanı + sahte Instagram.

Çalıştırma: HARFINGO_TEST_DB='host=/var/tmp/pgtest dbname=postgres' python -m pytest sunucu/harfingo/testler -q
(Her test oturumu kendi veritabanını açar ve sonunda siler.)
"""
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import pytest

from harfingo import ayar, db
from harfingo.etkilesim import degerlendir, sorgular, toplayici
from harfingo.golge import karsilastir
from harfingo.icerik import ice_aktar, paket
from harfingo.yayin import adaptor, motor

YONETIM = os.environ.get('HARFINGO_TEST_DB')
REPO = Path(__file__).resolve().parents[3]
pytestmark = pytest.mark.skipif(not YONETIM, reason='HARFINGO_TEST_DB yok')
TR = ayar.TR


@pytest.fixture(scope='module')
def dsn():
    ad = 'harfingo_test_' + uuid.uuid4().hex[:8]
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'CREATE DATABASE {ad}')
    hedef = YONETIM.replace('dbname=postgres', f'dbname={ad}')
    ayar.REPO = REPO
    db.goc(hedef)
    yield hedef
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'DROP DATABASE {ad} WITH (FORCE)')


@pytest.fixture
def c(dsn):
    with db.baglan(dsn) as c:
        yield c


def test_goc_tekrar_calisir(dsn):
    assert db.goc(dsn) == []


def test_ice_aktar_ve_idempotent(dsn, c):
    simdi = datetime(2026, 12, 14, 8, 0, tzinfo=TR)
    pk = paket.oku(REPO, bot_onay={})
    with c.transaction():
        oz = ice_aktar.aktar(c, pk, simdi)
    assert oz['paylasim_yeni'] >= 40 and not [u for u in oz['uyarilar'] if 'medya dosyası yok' in u and '2026-12-1' in u]
    with c.transaction():
        oz2 = ice_aktar.aktar(c, pk, simdi)
    assert oz2['paylasim_yeni'] == 0 and oz2['paylasim_degisen'] == 0 and oz2['paylasim_iptal'] == 0
    b = c.execute("SELECT * FROM ig.bulmaca WHERE seri='bul_bakalim' AND no=5").fetchone()
    assert b['cevap'] == 'SAGALASSOS' and b['format'] == 'bb_harf'
    assert c.execute("SELECT count(*) n FROM ig.bulmaca WHERE seri='gunun_sorusu' AND no BETWEEN 8 AND 13").fetchone()['n'] == 6
    p = c.execute("SELECT * FROM ig.paylasim WHERE tarih='2026-12-15' AND saat='15:00'").fetchone()
    assert p['rol'] == 'story_sorusu' and p['bulmaca_id']
    o = {r['tarih'].isoformat(): r for r in c.execute('SELECT * FROM ig.onay')}
    assert o['2026-12-14']['kaynak'] == 'buffer' and not o['2026-12-14']['gecerli']
    assert o['2026-12-16']['kaynak'] == 'sohbet' and o['2026-12-16']['gecerli']


def test_yayin_golge(dsn, c):
    g = adaptor.GolgeYayinci()
    # 14 Aralık Buffer'da: sunucu hiçbir şey yapmaz
    assert motor.tur(c, g, datetime(2026, 12, 14, 12, 35, tzinfo=TR)) == []
    olan = motor.tur(c, g, datetime(2026, 12, 15, 9, 5, tzinfo=TR))
    assert [(p['saat'].strftime('%H:%M'), d) for p, d in olan] == [('09:00', 'golge')]
    olan = motor.tur(c, g, datetime(2026, 12, 15, 9, 6, tzinfo=TR))
    assert olan == []   # tekrar yok
    olan = motor.tur(c, g, datetime(2026, 12, 15, 12, 31, tzinfo=TR))
    assert [(p['saat'].strftime('%H:%M'), d) for p, d in olan] == [('12:30', 'golge')]


class SahteIG:
    def __init__(self, gonderiler, yorumlar):
        self.g, self.y, self.cagri = gonderiler, yorumlar, 0

    def hesap(self):
        return {'username': 'harfingo', 'followers_count': 120, 'follows_count': 3, 'media_count': 40}

    def gonderiler(self, n=25):
        return self.g

    def icgoru(self, mid):
        return {'reach': 500, 'views': 900, 'saved': 4, 'shares': 2, 'total_interactions': 30}

    def yorumlar(self, mid):
        return self.y.get(mid, [])


def _y(i, u, t, dk):
    return {'id': f'y{i}', 'username': u, 'text': t, 'timestamp': (datetime(2026, 12, 15, 9, 30, tzinfo=timezone.utc)
                                                                   + timedelta(minutes=dk)).isoformat()}


def test_etkilesim(dsn, c):
    g = [{'id': 'm5', 'caption': '🎯 BUL BAKALIM #5 · Harfleri diz!\n...', 'media_product_type': 'REELS',
          'timestamp': '2026-12-15T09:30:05+0000', 'comments_count': 5, 'like_count': 10, 'permalink': 'x'},
         {'id': 'm8', 'caption': '🧩 GÜNÜN SORUSU · 8 · ZORLUK 5/5', 'media_product_type': 'FEED',
          'timestamp': '2026-12-15T18:00:05+0000', 'comments_count': 2, 'like_count': 7, 'permalink': 'y'}]
    # 15.12.2026'dan itibaren doğru cevap arkadaş etiketiyle geçerli (ig_kosul): doğru bilenler birini etiketliyor
    y = {'m5': [_y(1, 'Ali', 'sagalassos @deniz', 5), _y(2, 'veli', 'Sagalasos', 3), _y(3, 'ayse', 'Siyez!! ve sagalassos @ece', 9),
                _y(4, 'can', 'siyez @kemal', 20), _y(5, 'harfingo', 'sagalassos', 1)],
         'm8': [_y(6, 'can', 'Kültepe @mert', 600), _y(7, 'ali', 'kultepe @nur', 610)]}
    ig = SahteIG(g, y)
    simdi = datetime(2026, 12, 15, 20, 0, tzinfo=timezone.utc)
    oz = toplayici.topla(c, ig, simdi)
    assert oz['medya'] == 2 and oz['yeni_yorum'] == 7 and oz['metrik'] == 2
    assert toplayici.topla(c, ig, simdi)['yorum_cekilen_medya'] == 0   # sayı değişmedi → yorum çekilmez
    n = degerlendir.degerlendir(c)
    assert n == 7   # 4 BB (harfingo hariç) + 1 story (can) + 2 GS
    assert degerlendir.degerlendir(c) == 0
    son = {r['yorum_ig_id']: r['sonuc'] for r in c.execute(
        "SELECT d.* FROM ig.deneme d JOIN ig.bulmaca b ON b.id=d.bulmaca_id WHERE b.seri='bul_bakalim'")}
    assert son == {'y1': 'dogru', 'y2': 'yakin', 'y3': 'dogru', 'y4': 'yanlis'}
    gun = datetime(2026, 12, 15).date()
    assert sorgular.ilk_bilenler(c, gun) == [('BUL BAKALIM #5', 'ali'), ('Story sorusu', 'can'), ('Günün Sorusu 8', 'can')]
    assert sorgular.gun_istatistigi(c, gun) == {'deneyen': 4, 'bilen': 3}
    sm = sorgular.sampiyonlar(c, datetime(2026, 12, 16, 9, 0, tzinfo=TR))
    assert sm[0] == ('can', 6, 2) and sm[1] == ('ali', 4, 2)
    assert sorgular.seri(c, 'can', gun) == 1
    e_st, y_st = karsilastir.story_ilk(c, gun, eski={'st_ilk': {'2026-12-15': 'can'}})
    assert e_st == y_st == 'can'
    oneriler = {x['grup']: x for x in sorgular.zorluk_onerisi(c, bugun=datetime(2026, 12, 16).date())}
    assert oneriler['bb_harf']['deneyen'] == 4 and oneriler['bb_harf']['bilen'] == 2 and oneriler['bb_harf']['oneri'] == 'veri az'
    assert oneriler['story_sorusu']['deneyen'] == 4 and oneriler['story_sorusu']['bilen'] == 1
    assert oneriler['gunun_sorusu']['bilme_orani'] == 1.0


def test_cevaplayici_ve_sampiyon(dsn, c):
    """test_etkilesim'in yorumları üzerinde: eski ig_oto kurallarıyla aynı kararlar (gölge)."""
    from datetime import date
    from harfingo.etkilesim import cevaplayici, sampiyon
    simdi = datetime(2026, 12, 15, 20, 0, tzinfo=timezone.utc)
    say = cevaplayici.uygula(c, None, 'golge', simdi)
    k = {r['yorum_ig_id']: r for r in c.execute("SELECT * FROM ig.cevap WHERE mod = 'golge'")}
    assert {i: r['kategori'] for i, r in k.items()} == {'y2': 'yakin', 'y1': 'bb_ilk', 'y3': 'bb_dogru', 'y4': 'st_ilk',
                                                       'y6': 'ilk', 'y7': 'dogru'}
    assert '@ali' in k['y1']['mesaj'] and 'SAGALASSOS' not in k['y1']['mesaj'].upper()   # cevabı asla söylemez
    assert sum(say.values()) == 6 and cevaplayici.uygula(c, None, 'golge', simdi) == {}  # ikinci tur: yeni karar yok
    # ertesi gün BUL BAKALIM'a gelen yanlış tahmin (24 saati geçti) → ipucu yok, atlanır
    c.execute("INSERT INTO ig.yorum (ig_id, medya_ig_id, kullanici_id, metin, an) "
              "SELECT 'y9', 'm5', id, 'giresun', '2026-12-16T12:00:00+00:00' FROM ig.kullanici WHERE kullanici_adi = 'veli'")
    c.execute("INSERT INTO ig.yorum (ig_id, medya_ig_id, kullanici_id, metin, an) "
              "SELECT 'y10', 'm8', id, 'nemrut', '2026-12-16T01:00:00+00:00' FROM ig.kullanici WHERE kullanici_adi = 'veli'")
    c.commit(); degerlendir.degerlendir(c)
    # y9: veli bu gönderide zaten cevap aldı → kişi başına tek cevap kuralı önce gelir, hiç kaydedilmez (eskisiyle aynı)
    # y10: Günün Sorusu'na ertesi gün 09:00'dan sonra gelen yanlış tahmin → ipucu yok, atlanır
    assert cevaplayici.uygula(c, None, 'golge', datetime(2026, 12, 16, 12, 5, tzinfo=timezone.utc)) == {'atla_sure': 1}
    assert c.execute("SELECT kategori FROM ig.cevap WHERE yorum_ig_id = 'y10'").fetchone()['kategori'] == 'atla_sure'
    # gece raporu karşılaştırması: eski sistem y1, y2, y3, y4, y6 işlemiş, y7'yi işlememiş
    n, nc, ortak, farklar = karsilastir.cevaplar(c, date(2026, 12, 15), eski={'cevaplanan': ['y1', 'y2', 'y3', 'y4', 'y6']},
                                                 simdi=datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc))
    assert (n, nc) == (6, 6) and len(farklar) == 1 and farklar[0].startswith('@ali: yeni=dogru')
    # pazartesi şampiyonları
    assert sampiyon.tur(c, None, 'golge', datetime(2026, 12, 21, 9, 5, tzinfo=TR)) == 'golge'
    assert sampiyon.tur(c, None, 'golge', datetime(2026, 12, 21, 9, 35, tzinfo=TR)) is None
    y_l, e_l = karsilastir.sampiyon_karsilastir(c, date(2026, 12, 21), eski={'sampiyon': {
        'hafta': '2026-52', 'liste': [['can', 6, 2], ['ali', 4, 2], ['ayse', 1, 1]]}})
    assert y_l == e_l == [['can', 6, 2], ['ali', 4, 2], ['ayse', 1, 1]]


def test_onaysiz_gun_suresi_gecince_iptal(dsn, c):
    c.execute("UPDATE ig.onay SET gecerli=false, kaynak='telegram:2026-12-14' WHERE tarih='2026-12-17'"); c.commit()
    g = adaptor.GolgeYayinci()
    assert motor.tur(c, g, datetime(2026, 12, 17, 9, 30, tzinfo=TR)) == []
    assert [d for _, d in motor.tur(c, g, datetime(2026, 12, 17, 10, 31, tzinfo=TR))] == ['iptal']
    c.execute("UPDATE ig.onay SET gecerli=true, kaynak='sohbet' WHERE tarih='2026-12-17'"); c.commit()


def test_karsilastir_yayin(dsn, c):
    gun = datetime(2026, 12, 15).date()
    eski = {'2026-12-15|09:00|gun8/story1.jpg': {'durum': 'yayinda'}, '2026-12-15|12:30|gun8/reel1.mp4': {'durum': 'yayinda'}}
    satir, uyusmaz = karsilastir.yayin(c, gun, eski)
    assert uyusmaz == [] and len(satir) == 5
    eski.pop('2026-12-15|12:30|gun8/reel1.mp4')
    assert len(karsilastir.yayin(c, gun, eski)[1]) == 1


def test_paketten_cikan_gelecek_paylasim_iptal(dsn, c):
    pk = paket.oku(REPO, bot_onay={})
    pk.paylasimlar = [p for p in pk.paylasimlar if not (str(p.tarih) == '2026-12-20' and p.saat.hour == 21)]
    with c.transaction():
        oz = ice_aktar.aktar(c, pk, datetime(2026, 12, 15, 10, 0, tzinfo=TR))
    assert oz['paylasim_iptal'] == 1
    with c.transaction():
        oz = ice_aktar.aktar(c, paket.oku(REPO, bot_onay={}), datetime(2026, 12, 15, 10, 0, tzinfo=TR))
    assert oz['paylasim_degisen'] == 1
