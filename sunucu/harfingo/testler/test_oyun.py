"""Oyun içeriği: içe aktar → veritabanından levels.json üret → eski hattın (gunluk.py birlestir) çıktısıyla bayt bayt aynı mı?

Çalıştırma: HARFINGO_TEST_DB='host=/var/tmp/pgtest dbname=postgres' python -m pytest sunucu/harfingo/testler -q
"""
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
import pytest

from harfingo import ayar, db
from harfingo.oyun import disa_aktar, ice_aktar, kaynak, sorgular

YONETIM = os.environ.get('HARFINGO_TEST_DB')
REPO = Path(__file__).resolve().parents[3]
pytestmark = pytest.mark.skipif(not YONETIM, reason='HARFINGO_TEST_DB yok')


@pytest.fixture(scope='module')
def ortam(tmp_path_factory):
    d = tmp_path_factory.mktemp('icerik')
    ayar.REPO = REPO
    os.environ['HARFINGO_ICERIK_DURUM'] = str(d)
    os.environ['HARFINGO_YAYIN'] = str(d)
    taban = REPO / 'sunucu' / 'icerik' / 'levels.json'
    gl = REPO / 'sunucu' / 'tools' / 'gunluk.py'
    subprocess.run([sys.executable, '-I', str(gl), 'uret', str(taban), str(d)], check=True, capture_output=True)
    subprocess.run([sys.executable, '-I', str(gl), 'birlestir', str(taban), str(d), str(d / 'levels.json')], check=True)
    ad = 'harfingo_test_' + uuid.uuid4().hex[:8]
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'CREATE DATABASE {ad}')
    dsn = YONETIM.replace('dbname=postgres', f'dbname={ad}')
    db.goc(dsn)
    yield dsn, d
    with psycopg.connect(YONETIM, autocommit=True) as c:
        c.execute(f'DROP DATABASE {ad} WITH (FORCE)')


def test_aktar_ve_bayt_bayt_ayni(ortam):
    dsn, d = ortam
    with db.islem(dsn) as c:
        oz = ice_aktar.aktar(c)
    taban = json.load(open(REPO / 'sunucu' / 'icerik' / 'levels.json', encoding='utf-8'))
    seviye = sum(len(t) for tiers in taban['levelTiers'].values() for t in tiers)
    assert oz['yeni'] == seviye + 243 + 120 + 3 * len(json.load(open(d / 'gunluk.json'))['iller'])
    with db.baglan(dsn) as c:
        ok, aciklama = disa_aktar.karsilastir(c)
        assert ok, aciklama
        assert len(disa_aktar.govde(c).get('wordle', [])) > 200
        yayin = json.load(open(d / 'levels.json', encoding='utf-8'))
        govde = disa_aktar.govde(c)
        assert json.dumps(govde, ensure_ascii=False, separators=(',', ':')) == \
            json.dumps({k: yayin[k] for k in kaynak.GOVDE + kaynak.HAVUZLAR if k in yayin}, ensure_ascii=False, separators=(',', ':'))


def test_degismeyen_kaynak_tekrar_aktarilmaz(ortam):
    dsn, _ = ortam
    with db.islem(dsn) as c:
        oz = ice_aktar.aktar(c)
    assert oz == {'taban': 'aynı', 'uretilen': 'aynı', 'yeni': 0, 'degisen': 0, 'pasif': 0}


def test_uretilen_tarihce_kalir(ortam):
    """gunluk.json'da bir il yeni günle değişince eski set veritabanında kalır, dışa aktarım yenisini kullanır."""
    dsn, d = ortam
    durum = json.load(open(d / 'gunluk.json', encoding='utf-8'))
    plaka, v = next(iter(durum['iller'].items()))
    v2 = json.loads(json.dumps(v)); v2['gun'] = '2027-03-01'; v2['seviyeler'] = list(reversed(v2['seviyeler']))
    durum2 = {'iller': {**durum['iller'], plaka: v2}}
    yol = d / 'gunluk2.json'; yol.write_text(json.dumps(durum2, ensure_ascii=False), encoding='utf-8')
    with db.islem(dsn) as c:
        oz = ice_aktar.aktar(c, uretilen_yolu=yol)
        assert oz['yeni'] == 3
        assert c.execute("SELECT count(DISTINCT gecerli_gun) n FROM oyun.bulmaca WHERE kaynak='uretilen' AND il_plaka=%s",
                         (int(plaka),)).fetchone()['n'] == 2
        assert disa_aktar.govde(c)['dailyCity'][plaka] == v2['seviyeler']


def test_sorgular(ortam):
    dsn, _ = ortam
    with db.baglan(dsn) as c:
        k = sorgular.kelime(c, 'vapur')
        assert k['izgarada'] >= 1 and 34 in k['iller']
        doc = json.load(open(REPO / 'sunucu' / 'icerik' / 'levels.json', encoding='utf-8'))
        ilk = doc['levelTiers']['34'][0][0]
        harfler = ''.join(reversed(ilk[0]))  # aynı harf seti, başka sıra
        assert sorgular.harf_seti_kullanildi_mi(c, harfler)[0]['kimlik'] == '34.0.0'
        il = {r['plaka']: r for r in sorgular.il_ozeti(c)}
        assert len(il) == 81 and il[34]['ad'] == 'İstanbul' and il[34]['seviye'] > 0
        izgara = {g[0] for t in doc['levelTiers'].values() for lst in t for L in lst for g in L[3]}
        izgara |= {g[0] for v in doc['dailyCity'].values() for L in v for g in L[3]} | {g[0] for L in doc['dailyData'] for g in L[3]}
        assert len(sorgular.sozlukte_olmayan_izgara_kelimeleri(c, 1000)) == len(izgara - set(doc['dictionary']))
        assert sorgular.kelime(c, 'kars')['sozlukte'] is True   # il adları sözlükte (14.12.2026)


def test_pasif(ortam, tmp_path):
    dsn, _ = ortam
    doc = json.load(open(REPO / 'sunucu' / 'icerik' / 'levels.json', encoding='utf-8'))
    doc['levelTiers']['34'][0].pop(0)
    yol = tmp_path / 'levels.json'; yol.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
    with db.baglan(dsn) as c:   # kaydetmeden (sonunda geri alınır)
        oz = ice_aktar.aktar(c, taban_yolu=yol)
        assert oz['pasif'] == 1
        assert disa_aktar.govde(c)['levelTiers']['34'][0] == doc['levelTiers']['34'][0]
        c.rollback()
