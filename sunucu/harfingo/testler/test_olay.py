"""Bölüm olayları: doğrulama, /v1/oyun/olay ucu (gerçek HTTP isteği), zor bölüm sorgusu."""
import json
import os
import uuid

import psycopg
import pytest

from harfingo import ayar, db
from harfingo.oyun import olay

YONETIM = os.environ.get('HARFINGO_TEST_DB')
pytestmark = pytest.mark.skipif(not YONETIM, reason='HARFINGO_TEST_DB yok')
UID = 'test' + 'a' * 20


@pytest.fixture(scope='module')
def dsn():
    ad = 'harfingo_test_' + uuid.uuid4().hex[:8]
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'CREATE DATABASE {ad}')
    hedef = YONETIM.replace('dbname=postgres', f'dbname={ad}')
    db.goc(hedef)
    yield hedef
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'DROP DATABASE {ad} WITH (FORCE)')


def test_dogrula():
    uid, surum, s = olay.dogrula({'uid': UID, 'surum': '1.0.9+19', 'olaylar': [
        {'olay': 'basla', 'tur': 'seviye', 'bolum': '34.0.1', 'harfler': 'TİEMSİ', 'plaka': 34},
        {'olay': 'bitir', 'tur': 'seviye', 'bolum': '34.0.1', 'harfler': 'TİEMSİ', 'sure': 95, 'ipucu': 1, 'yanlis': 4},
        {'olay': 'bitir', 'tur': 'gunun_sehri', 'harfler': 'OTABZĞ', 'plaka': 34, 'asama': 0, 'sure': 40},
        {'olay': 'hack', 'tur': 'seviye', 'bolum': '1.0.0', 'harfler': 'AB'},          # bilinmeyen olay
        {'olay': 'basla', 'tur': 'seviye', 'bolum': "1;DROP", 'harfler': 'AB'},        # bozuk kimlik
        {'olay': 'basla', 'tur': 'seviye', 'bolum': '1.0.0', 'harfler': 'ab<script>'},  # bozuk harf
        {'olay': 'bitir', 'tur': 'seviye', 'bolum': '1.0.0', 'harfler': 'ABC', 'sure': -5, 'ipucu': True}]})
    assert len(s) == 4
    assert s[0][4] == ''.join(sorted('TİEMSİ')) and s[2][3] is None and s[2][6] == 0
    assert s[3][7] is None and s[3][8] is None   # negatif süre ve bool ipucu atılır
    for kotu in ({}, {'uid': 'kisa', 'olaylar': [{}]}, {'uid': UID, 'olaylar': []}, [1]):
        with pytest.raises(ValueError):
            olay.dogrula(kotu)


def test_uc_ve_zor_bolumler(dsn, monkeypatch):
    fastapi = pytest.importorskip('fastapi')
    from fastapi.testclient import TestClient
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'api'))
    monkeypatch.setattr(ayar, 'DB_DSN', dsn)
    import main
    k = TestClient(main.app)
    # 6 kişi 34.1.3'e başlıyor, 2'si bitiriyor; 6 kişi 6.0.0'a başlıyor, 6'sı bitiriyor
    for i in range(6):
        uid = f'oyuncu{i:02d}' + 'x' * 10
        ol = [{'olay': 'basla', 'tur': 'seviye', 'bolum': '34.1.3', 'harfler': 'KARSİN', 'plaka': 34},
              {'olay': 'basla', 'tur': 'seviye', 'bolum': '6.0.0', 'harfler': 'ANKAR', 'plaka': 6},
              {'olay': 'bitir', 'tur': 'seviye', 'bolum': '6.0.0', 'harfler': 'ANKAR', 'sure': 60, 'ipucu': 0}]
        if i < 2:
            ol.append({'olay': 'bitir', 'tur': 'seviye', 'bolum': '34.1.3', 'harfler': 'KARSİN', 'sure': 300 + i, 'ipucu': 3})
        else:
            ol.append({'olay': 'birak', 'tur': 'seviye', 'bolum': '34.1.3', 'harfler': 'KARSİN', 'sure': 120, 'bulunan': 2, 'toplam': 5})
        r = k.post('/v1/oyun/olay', content=json.dumps({'uid': uid, 'surum': '1.0', 'olaylar': ol}))
        assert r.status_code == 200 and r.json() == {'ok': True, 'n': len(ol)}, r.text
    assert k.post('/v1/oyun/olay', content='{bozuk').status_code == 400
    assert k.post('/v1/oyun/olay', content='x' * 40000).status_code == 413
    with db.baglan(dsn) as c:
        z = olay.zor_bolumler(c)
        assert z[0]['bolum'] == '34.1.3' and z[0]['baslayan'] == 6 and z[0]['bitiren'] == 2
        assert float(z[0]['bitirme_orani']) == 0.33 and z[1]['bolum'] == '6.0.0'
        ist = {r['bolum']: r for r in c.execute('SELECT * FROM oyun.bolum_istatistik')}
        assert ist['34.1.3']['birakan'] == 4 and float(ist['6.0.0']['bitirme_orani']) == 1.0
        from harfingo.oyuncu import analiz
        from datetime import date
        assert '🧗 En zor bölümler' in analiz.rapor(c, date.today()) and '34.1.3 %33 bitirme' in analiz.rapor(c, date.today())


def test_hata_bildirimi(monkeypatch):
    pytest.importorskip('fastapi')
    from fastapi.testclient import TestClient
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'api'))
    import main
    giden = []
    monkeypatch.setattr(main.play, 'telegram', lambda m: giden.append(m) or True)
    k = TestClient(main.app)
    g = {'alan': 'google_kayit', 'kod': 'unknownError', 'detay': '[10] DEVELOPER_ERROR', 'surum': '1.4.0+40', 'uid': 'test-uid-123'}
    assert k.post('/v1/hata', json=g).status_code == 200
    assert 'google_kayit' in giden[0] and 'unknownError' in giden[0]
    assert k.post('/v1/hata', json={'kod': 'x'}).status_code == 400
    for _ in range(2):
        k.post('/v1/hata', json=g)
    assert k.post('/v1/hata', json=g).status_code == 429  # oyuncu başına günde 3
