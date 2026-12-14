"""SQLite aynası: içerik servisinin oluşturduğu tablolarla (aynı CREATE ifadeleri) sahte dosyalar → PostgreSQL."""
import os
import sqlite3
import time
import uuid

import psycopg
import pytest

from harfingo import db
from harfingo.oyuncu import ayna

YONETIM = os.environ.get('HARFINGO_TEST_DB')
pytestmark = pytest.mark.skipif(not YONETIM, reason='HARFINGO_TEST_DB yok')

SEMALAR = {
    'oyuncu_durum.db': ['CREATE TABLE IF NOT EXISTS durum(uid TEXT PRIMARY KEY, ad TEXT, il INT, seviye INT, kelime INT, puan INT, surum TEXT, son REAL)'],
    'kayit.db': ['CREATE TABLE IF NOT EXISTS kayit(uid TEXT PRIMARY KEY, veri TEXT, seviye INT, puan INT, surum TEXT, zaman REAL)'],
    'satin_almalar.db': ['CREATE TABLE IF NOT EXISTS jeton (ozet TEXT PRIMARY KEY, sku TEXT, uid TEXT, siparis TEXT, test INT, zaman TEXT)'],
    'odul.db': ['CREATE TABLE IF NOT EXISTS kod(kod TEXT PRIMARY KEY, altin INT, adet INT, kullanilan INT DEFAULT 0, bitis TEXT, aciklama TEXT, olusturma REAL)',
                'CREATE TABLE IF NOT EXISTS kod_kullanim(kod TEXT, uid TEXT, zaman REAL, PRIMARY KEY(kod, uid))',
                'CREATE TABLE IF NOT EXISTS davet_kodu(uid TEXT PRIMARY KEY, kod TEXT UNIQUE, olusturma REAL)',
                'CREATE TABLE IF NOT EXISTS davet(davetli TEXT PRIMARY KEY, davetci TEXT, zaman REAL, odul_hak REAL, odul_alindi REAL)'],
    'huni.db': ['CREATE TABLE IF NOT EXISTS huni(gun TEXT, adim TEXT, davet TEXT, sayi INT, PRIMARY KEY(gun, adim, davet))'],
}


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


def _sq(d, dosya, *ifadeler):
    c = sqlite3.connect(d / dosya)
    for s in SEMALAR[dosya]:
        c.execute(s)
    for sql, p in ifadeler:
        c.execute(sql, p)
    c.commit(); c.close()


def test_ayna(dsn, tmp_path):
    simdi = time.time()
    _sq(tmp_path, 'oyuncu_durum.db', ('INSERT INTO durum VALUES(?,?,?,?,?,?,?,?)', ('u1aaaaaaaaaa', 'Ali', 34, 12, 300, 4500, '1.0.3', simdi)),
        ('INSERT INTO durum VALUES(?,?,?,?,?,?,?,?)', ('u2bbbbbbbbbb', 'Ayşe', 6, 3, 40, 500, '1.0.3', simdi - 86400 * 3)))
    _sq(tmp_path, 'kayit.db', ('INSERT INTO kayit VALUES(?,?,?,?,?,?)', ('u1aaaaaaaaaa', '{"altin": 5}', 12, 4500, '1.0.3', simdi)))
    _sq(tmp_path, 'satin_almalar.db', ('INSERT INTO jeton VALUES(?,?,?,?,?,?)', ('oz1', 'altin_100', 'u1aaaaaaaaaa', 'GPA.1', 1, '2026-12-13T10:00:00+03:00')))
    _sq(tmp_path, 'odul.db', ('INSERT INTO kod VALUES(?,?,?,0,?,?,?)', ('KIS26', 50, 100, '2027-01-01', 'kış', simdi)),
        ('INSERT INTO kod_kullanim VALUES(?,?,?)', ('KIS26', 'u1aaaaaaaaaa', simdi)),
        ('INSERT INTO davet VALUES(?,?,?,NULL,NULL)', ('u2bbbbbbbbbb', 'u1aaaaaaaaaa', simdi)))
    _sq(tmp_path, 'huni.db', ('INSERT INTO huni VALUES(?,?,?,?)', ('2026-12-13', 'grup', 'abc', 3)))
    with db.islem(dsn) as c:
        oz = ayna.yansit(c, tmp_path)
    assert oz['durum']['satir'] == 2 and oz['huni']['satir'] == 1 and oz['durum_gunluk'] == 1   # yalnızca bugün oynayan
    with db.islem(dsn) as c:
        assert set(ayna.yansit(c, tmp_path)) == {'durum_gunluk'}   # dosyalar değişmedi
    # güncelleme + silme
    _sq(tmp_path, 'odul.db', ('UPDATE kod SET kullanilan = 1 WHERE kod = ?', ('KIS26',)),
        ('UPDATE davet SET odul_hak = ? WHERE davetli = ?', (simdi, 'u2bbbbbbbbbb')))
    _sq(tmp_path, 'oyuncu_durum.db', ('DELETE FROM durum WHERE uid = ?', ('u2bbbbbbbbbb',)))
    with db.islem(dsn) as c:
        oz = ayna.yansit(c, tmp_path)
        assert oz['durum'] == {'satir': 1, 'degisen': 0, 'silinen': 1}
        assert c.execute("SELECT kullanilan FROM oyuncu.odul_kod WHERE kod='KIS26'").fetchone()['kullanilan'] == 1
        assert c.execute("SELECT odul_hak FROM oyuncu.davet").fetchone()['odul_hak'] is not None
        k = c.execute('SELECT * FROM oyuncu.kayit').fetchone()
        assert k['boyut'] == len('{"altin": 5}') and 'veri' not in k
        assert c.execute('SELECT test FROM oyuncu.satin_alma').fetchone()['test'] is True
        assert c.execute('SELECT oynayan FROM oyuncu.gunluk_ozet').fetchone()['oynayan'] == 1


def test_analiz(dsn):
    from datetime import date, datetime, timedelta
    from harfingo import ayar
    from harfingo.oyuncu import analiz
    bugun = date(2027, 1, 20)
    with db.islem(dsn) as c:
        c.execute('DELETE FROM oyuncu.durum_gunluk'); c.execute('DELETE FROM oyuncu.durum')
        # a: 10'unda başladı, 11 ve 17'de oynadı · b: 10'unda başladı, bir daha gelmedi · c: 19'unda başladı (d1 ölçülemez)
        for uid, gunler in (('a', [10, 11, 17]), ('b', [10]), ('c', [19])):
            for g in gunler:
                c.execute('INSERT INTO oyuncu.durum_gunluk (gun, uid, seviye) VALUES (%s,%s,%s)', (date(2027, 1, g), uid, g))
        for uid, ad, il, sv, gun in (('a', 'Ali', 34, 17, 17), ('b', 'Bora', 6, 4, 10), ('c', 'Can', 6, 4, 19), ('d', 'Dila', 6, 4, 1)):
            c.execute('INSERT INTO oyuncu.durum (uid, ad, il, seviye, son) VALUES (%s,%s,%s,%s,%s)',
                      (uid, ad, il, sv, datetime(2027, 1, gun, 12, tzinfo=ayar.TR)))
        k = {r['gun'].day: r for r in analiz.geri_donus(c, bugun)}
        assert (k[10]['yeni'], k[10]['d1'], k[10]['d7']) == (2, 1, 1) and k[19]['d1'] is None
        assert analiz.ozet_oran(list(k.values()), 'd1') == (0.5, 2)
        assert [r['uid'] for r in analiz.kayip_riski(c, bugun)] == ['a', 'b']   # d 19 gündür yok: 14 günü aştı
        t = analiz.takilma_noktalari(c, bugun)
        assert (t[0]['il'], t[0]['seviye'], t[0]['kisi']) == (6, 4, 2)          # b ve d; c yeni oynadı
        metin = analiz.rapor(c, bugun)
        assert 'Ertesi gün dönen: %50' in metin and 'Kayıp riski: 2' in metin
