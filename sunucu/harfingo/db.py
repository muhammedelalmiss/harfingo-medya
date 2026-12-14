"""PostgreSQL bağlantısı ve şema göçleri.

Göçler harfingo/migrations/NNN_ad.sql dosyalarıdır; sırayla, her biri kendi işleminde (transaction) bir kez uygulanır
ve ig_sema.goc tablosuna yazılır. Uygulanmış bir göç dosyası sonradan değişirse hata verilir (yeni göç yazılmalı).
"""
import hashlib
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from . import ayar

GOCLER = Path(__file__).resolve().parent / 'migrations'


def baglan(dsn=None):
    return psycopg.connect(dsn or ayar.DB_DSN, row_factory=dict_row, autocommit=False)


@contextmanager
def islem(dsn=None):
    """with islem() as c: ... — hata olursa geri alınır, olmazsa kaydedilir."""
    c = baglan(dsn)
    try:
        with c.transaction():
            yield c
    finally:
        c.close()


def goc(dsn=None, yaz=print):
    """Bekleyen göçleri uygular; uygulanan dosya adlarını döndürür."""
    uygulanan = []
    with baglan(dsn) as c:
        c.execute('CREATE SCHEMA IF NOT EXISTS ig_sema')
        c.execute('CREATE TABLE IF NOT EXISTS ig_sema.goc (ad text PRIMARY KEY, ozet text NOT NULL, '
                  'an timestamptz NOT NULL DEFAULT now())')
        c.commit()
        # Aynı anda iki göç çalışmasın
        c.execute("SELECT pg_advisory_lock(hashtext('harfingo-goc'))")
        try:
            onceki = {r['ad']: r['ozet'] for r in c.execute('SELECT ad, ozet FROM ig_sema.goc')}
            for f in sorted(GOCLER.glob('*.sql')):
                sql = f.read_text(encoding='utf-8')
                ozet = hashlib.sha256(sql.encode()).hexdigest()[:16]
                if f.name in onceki:
                    if onceki[f.name] != ozet:
                        raise RuntimeError(f'uygulanmış göç değişmiş: {f.name} (yeni bir göç dosyası yazın)')
                    continue
                with c.transaction():
                    c.execute(sql)
                    c.execute('INSERT INTO ig_sema.goc (ad, ozet) VALUES (%s, %s)', (f.name, ozet))
                uygulanan.append(f.name)
                yaz(f'göç uygulandı: {f.name}')
        finally:
            c.execute("SELECT pg_advisory_unlock(hashtext('harfingo-goc'))")
            c.commit()
    return uygulanan
