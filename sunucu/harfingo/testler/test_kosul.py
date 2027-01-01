"""Instagram katılım şartı: arkadaş etiketi olmayan doğru cevap geçersiz (tools/ig_kosul.py + ig.dogru_bilen)."""
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import pytest

from harfingo import ayar, db

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'sunucu' / 'tools'))
import ig_kosul  # noqa: E402

TR = timezone(timedelta(hours=3))
YONETIM = os.environ.get('HARFINGO_TEST_DB')


def test_etiketli():
    assert ig_kosul.etiketli('KAYSERİ @ali_veli bak', 'ayse')
    assert not ig_kosul.etiketli('KAYSERİ', 'ayse')
    assert not ig_kosul.etiketli('KAYSERİ @harfingo', 'ayse')
    assert not ig_kosul.etiketli('@ayse KAYSERİ', 'ayse')     # kendini etiketlemek sayılmaz
    assert ig_kosul.etiketli('@Mehmet.K', 'ayse')


def test_gecerli_zamanlar():
    yz = [{'username': 'a', 'text': 'kars', 'timestamp': '2026-12-15T10:00:00+0000'},
          {'username': 'b', 'text': 'kars @x', 'timestamp': '2026-12-15T10:05:00+0000'},
          {'username': 'a', 'text': '@y bak', 'timestamp': '2026-12-15T10:10:00+0000'},
          {'username': 'c', 'text': 'kars', 'timestamp': '2026-12-15T10:01:00+0000'}]
    hedef = lambda t: 'kars' in t  # noqa: E731
    v = ig_kosul.gecerli_zamanlar(yz, hedef, kural=True)
    assert v == {'b': '2026-12-15T10:05:00+0000', 'a': '2026-12-15T10:10:00+0000'}   # c etiketsiz: geçersiz
    assert min(v, key=v.get) == 'b'     # a önce yazdı ama etiketi sonra geldi
    assert set(ig_kosul.gecerli_zamanlar(yz, hedef, kural=False)) == {'a', 'b', 'c'}


def test_kosul_ekle():
    cap = '🎯 BUL BAKALIM #7 · Harfleri diz!\n\nCevabını yorumlara yaz 👇\n\n#harfingo #bulmaca'
    yeni = ig_kosul.kosul_ekle(cap)
    assert 'Katılım şartları' in yeni and yeni.endswith('#harfingo #bulmaca')
    assert yeni.index('Katılım') < yeni.index('#harfingo')
    assert yeni.index('linkten indir') < yeni.index('Katılım')     # indirme çağrısı şartlardan önce
    assert ig_kosul.kosul_ekle(yeni) == yeni                      # iki kez eklenmez
    assert ig_kosul.kosul_ekle('Güzel bir gün 🌞 #harfingo') == 'Güzel bir gün 🌞 #harfingo'   # soru değil


def test_kural_tarihi():
    assert not ig_kosul.kural_var(datetime(2026, 12, 14, 23, 59, tzinfo=TR))
    assert ig_kosul.kural_var(datetime(2026, 12, 15, 0, 0, tzinfo=TR))
    assert ig_kosul.kural_var('2026-12-15T09:00:00+0000')


@pytest.mark.skipif(not YONETIM, reason='HARFINGO_TEST_DB yok')
def test_dogru_bilen_gorunumu():
    ad = 'harfingo_test_' + uuid.uuid4().hex[:8]
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'CREATE DATABASE {ad}')
    hedef = YONETIM.replace('dbname=postgres', f'dbname={ad}')
    try:
        ayar.REPO = REPO
        db.goc(hedef)
        with db.islem(hedef) as c:
            def bulmaca(no):
                return c.execute("INSERT INTO ig.bulmaca (seri, format, no, cevap, cevap_sade, kaynak) VALUES "
                                 "('gunun_sorusu', 'hard', %s, 'KARS', 'kars', %s) RETURNING id", (no, f't{no}')).fetchone()['id']
            def kisi(ad_):
                return c.execute('INSERT INTO ig.kullanici (kullanici_adi) VALUES (%s) RETURNING id', (ad_,)).fetchone()['id']
            def yorum(yid, medya, k, metin, an, b=None, sonuc=None):
                c.execute('INSERT INTO ig.yorum (ig_id, medya_ig_id, kullanici_id, metin, an) VALUES (%s,%s,%s,%s,%s)',
                          (yid, medya, k, metin, an))
                if sonuc:
                    c.execute('INSERT INTO ig.deneme VALUES (%s,%s,%s,%s,%s)', (yid, b, sonuc, k, an))
            yeni, eski = bulmaca(1), bulmaca(2)
            t0 = datetime(2026, 12, 15, 21, 0, tzinfo=TR); te = datetime(2026, 12, 13, 21, 0, tzinfo=TR)
            c.execute("INSERT INTO ig.medya (ig_id, yayin_an, bulmaca_id) VALUES ('m1', %s, %s), ('m2', %s, %s)", (t0, yeni, te, eski))
            a, b_, d = kisi('ayse'), kisi('bora'), kisi('deniz')
            m = lambda dk: t0 + timedelta(minutes=dk)  # noqa: E731
            yorum('y1', 'm1', a, 'KARS', m(1), yeni, 'dogru')            # ayşe önce bildi, etiket yok
            yorum('y2', 'm1', b_, 'kars @can', m(2), yeni, 'dogru')      # bora etiketle bildi
            yorum('y3', 'm1', a, '@ece sen de dene', m(5))               # ayşe sonradan etiketledi
            yorum('y4', 'm1', d, 'kars', m(3), yeni, 'dogru')            # deniz hiç etiketlemedi
            yorum('y5', 'm2', d, 'kars', te + timedelta(minutes=1), eski, 'dogru')   # eski gönderi: kural yok
            r = c.execute('SELECT kullanici_adi, sira FROM ig.dogru_bilen WHERE bulmaca_id = %s ORDER BY sira', (yeni,)).fetchall()
            assert [(x['kullanici_adi'], x['sira']) for x in r] == [('bora', 1), ('ayse', 2)]
            r = c.execute('SELECT kullanici_adi FROM ig.dogru_bilen WHERE bulmaca_id = %s', (eski,)).fetchall()
            assert [x['kullanici_adi'] for x in r] == ['deniz']
    finally:
        with psycopg.connect(YONETIM, autocommit=True) as c:
            c.execute(f'DROP DATABASE {ad} WITH (FORCE)')
