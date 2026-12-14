"""Sunucunun SQLite dosyalarını PostgreSQL'e yansıtır (yalnızca okuma; SQLite'a hiçbir şey yazmaz).

Her kaynak için: dosyanın imzası (boyut + değişme zamanı, + -wal/-journal) değişmediyse atlanır. Değiştiyse tablo
tamamen okunur; PostgreSQL'de eklenir/güncellenir ve SQLite'ta artık olmayan satırlar silinir. Bu tablolar
binlerce satır ölçeğinde; yüz binlere çıkınca zaman damgasına göre artımlı okumaya geçilir (TODO yeri: _oku).
"""
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .. import ayar

DIZIN = Path(os.environ.get('HARFINGO_DURUM', '/var/lib/harfingo'))


def _zaman(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(float(v), timezone.utc)
    try:
        z = datetime.fromisoformat(str(v))
        return z if z.tzinfo else z.replace(tzinfo=ayar.TR)
    except ValueError:
        return None


def _gun(v):
    try:
        return datetime.fromisoformat(str(v)).date()
    except ValueError:
        return None


# kaynak adı → (dosya, SELECT, hedef tablo, anahtar sütunlar, hedef sütunlar, dönüştürücü)
KAYNAKLAR = {
    'durum': ('oyuncu_durum.db', 'SELECT uid, ad, il, seviye, kelime, puan, surum, son FROM durum', 'oyuncu.durum', ('uid',),
              ('uid', 'ad', 'il', 'seviye', 'kelime', 'puan', 'surum', 'son'), lambda r: r[:7] + (_zaman(r[7]),)),
    'kayit': ('kayit.db', 'SELECT uid, seviye, puan, surum, zaman, length(veri) FROM kayit', 'oyuncu.kayit', ('uid',),
              ('uid', 'seviye', 'puan', 'surum', 'zaman', 'boyut'), lambda r: r[:4] + (_zaman(r[4]), r[5])),
    'satin_alma': ('satin_almalar.db', 'SELECT ozet, sku, uid, siparis, test, zaman FROM jeton', 'oyuncu.satin_alma', ('ozet',),
                   ('ozet', 'sku', 'uid', 'siparis', 'test', 'zaman'), lambda r: r[:4] + (bool(r[4]), _zaman(r[5]))),
    'odul_kod': ('odul.db', 'SELECT kod, altin, adet, kullanilan, bitis, aciklama, olusturma FROM kod', 'oyuncu.odul_kod', ('kod',),
                 ('kod', 'altin', 'adet', 'kullanilan', 'bitis', 'aciklama', 'olusturma'), lambda r: r[:6] + (_zaman(r[6]),)),
    'odul_kullanim': ('odul.db', 'SELECT kod, uid, zaman FROM kod_kullanim', 'oyuncu.odul_kullanim', ('kod', 'uid'),
                      ('kod', 'uid', 'zaman'), lambda r: r[:2] + (_zaman(r[2]),)),
    'davet_kodu': ('odul.db', 'SELECT uid, kod, olusturma FROM davet_kodu', 'oyuncu.davet_kodu', ('uid',),
                   ('uid', 'kod', 'olusturma'), lambda r: r[:2] + (_zaman(r[2]),)),
    'davet': ('odul.db', 'SELECT davetli, davetci, zaman, odul_hak, odul_alindi FROM davet', 'oyuncu.davet', ('davetli',),
              ('davetli', 'davetci', 'zaman', 'odul_hak', 'odul_alindi'), lambda r: r[:2] + tuple(_zaman(x) for x in r[2:])),
    'huni': ('huni.db', 'SELECT gun, adim, davet, sayi FROM huni', 'buyume.huni', ('gun', 'adim', 'davet'),
             ('gun', 'adim', 'davet', 'sayi'), lambda r: (_gun(r[0]), r[1], r[2] or '', r[3])),
}


def _imza(dosya):
    parcalar = []
    for ek in ('', '-wal', '-journal'):
        try:
            s = os.stat(f'{dosya}{ek}'); parcalar.append(f'{ek}{s.st_size}:{s.st_mtime_ns}')
        except OSError:
            pass
    return '|'.join(parcalar)


def _oku(dosya, sql):
    c = sqlite3.connect(f'file:{dosya}?mode=ro', uri=True, timeout=10)
    try:
        return c.execute(sql).fetchall()
    except sqlite3.OperationalError as e:
        if 'no such table' in str(e):
            return []
        raise
    finally:
        c.close()


def yansit(c, dizin=None, zorla=False):
    """Değişen kaynakları yansıtır. {kaynak: özet} döndürür. Bağlantı işlem içinde olmalı."""
    dizin = Path(dizin or DIZIN); oz = {}
    onceki = {r['kaynak']: r['imza'] for r in c.execute('SELECT kaynak, imza FROM oyuncu.ayna_durumu')}
    for ad, (dosya, sql, tablo, anahtar, sutun, cevir) in KAYNAKLAR.items():
        yol = dizin / dosya
        if not yol.exists():
            continue
        imza = _imza(yol)
        if not zorla and onceki.get(ad) == imza:
            continue
        satirlar = [cevir(tuple(r)) for r in _oku(yol, sql)]
        satirlar = [r for r in satirlar if all(r[sutun.index(k)] is not None for k in anahtar)]
        yer = ','.join(['%s'] * len(sutun)); guncel = [s for s in sutun if s not in anahtar]
        c.execute('DROP TABLE IF EXISTS _ayna')
        c.execute(f'CREATE TEMP TABLE _ayna (LIKE {tablo})')
        with c.cursor().copy(f'COPY _ayna ({",".join(sutun)}) FROM STDIN') as cp:
            for r in satirlar:
                cp.write_row(r)
        a = ','.join(anahtar)
        ekle = c.execute(f'INSERT INTO {tablo} ({",".join(sutun)}) SELECT {",".join(sutun)} FROM _ayna '
                         f'ON CONFLICT ({a}) DO UPDATE SET ({",".join(guncel)}) = ROW({",".join("EXCLUDED." + s for s in guncel)}) '
                         f'WHERE ROW({",".join(tablo + "." + s for s in guncel)}) IS DISTINCT FROM ROW({",".join("EXCLUDED." + s for s in guncel)})'
                         ).rowcount
        sil = c.execute(f'DELETE FROM {tablo} t WHERE NOT EXISTS (SELECT 1 FROM _ayna x WHERE '
                        + ' AND '.join(f'x.{k} = t.{k}' for k in anahtar) + ')').rowcount
        c.execute('DROP TABLE _ayna')
        c.execute('INSERT INTO oyuncu.ayna_durumu (kaynak, imza, satir) VALUES (%s,%s,%s) ON CONFLICT (kaynak) '
                  'DO UPDATE SET imza = EXCLUDED.imza, satir = EXCLUDED.satir, an = now()', (ad, imza, len(satirlar)))
        oz[ad] = {'satir': len(satirlar), 'degisen': ekle, 'silinen': sil}
    # günlük ilerleme: o gün oynayan oyuncuların gün sonu durumu (satır gün boyunca güncellenir)
    oz['durum_gunluk'] = c.execute(
        "INSERT INTO oyuncu.durum_gunluk (gun, uid, il, seviye, kelime, puan, surum, son) "
        "SELECT (now() AT TIME ZONE 'Europe/Istanbul')::date, uid, il, seviye, kelime, puan, surum, son FROM oyuncu.durum "
        "WHERE (son AT TIME ZONE 'Europe/Istanbul')::date = (now() AT TIME ZONE 'Europe/Istanbul')::date "
        'ON CONFLICT (gun, uid) DO UPDATE SET (il, seviye, kelime, puan, surum, son) = '
        '(EXCLUDED.il, EXCLUDED.seviye, EXCLUDED.kelime, EXCLUDED.puan, EXCLUDED.surum, EXCLUDED.son) '
        'WHERE (oyuncu.durum_gunluk.seviye, oyuncu.durum_gunluk.puan, oyuncu.durum_gunluk.son) IS DISTINCT FROM '
        '(EXCLUDED.seviye, EXCLUDED.puan, EXCLUDED.son)').rowcount
    return oz
