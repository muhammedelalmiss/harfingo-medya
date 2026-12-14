"""Haftanın şampiyonları story'si — eski tools/ig_oto.sampiyon_turu'nun veritabanı sürümü.

Pazartesi 09:00'dan sonra: son 7 günün listesi (doğru 1 puan, ilk bilen +2) veritabanından hesaplanır ve ig.sampiyon'a
yazılır. Canlı modda görsel eski çizim koduyla (ig_oto.sampiyon_gorseli) hazırlanır, Telegram'a önizleme gider ve 09:30'da
story paylaşılır. Gölge modda yalnızca liste kaydedilir (gece raporu eski sistemin listesiyle karşılaştırır).
"""
import random
from datetime import datetime

from psycopg.types.json import Jsonb

from .. import ayar
from . import sorgular
from .cevaplayici import _kaliplar


def tur(c, ig=None, mod='golge', simdi=None, bildir=print, foto=None):
    simdi = (simdi or datetime.now(ayar.TR)).astimezone(ayar.TR)
    if simdi.weekday() != 0 or simdi.hour < 9:
        return None
    hafta = simdi.strftime('%G-%V')
    k = c.execute('SELECT * FROM ig.sampiyon WHERE hafta = %s AND mod = %s', (hafta, mod)).fetchone()
    if k is None:
        liste = [list(x) for x in sorgular.sampiyonlar(c, simdi)]
        durum, dosya = ('bos' if not liste else 'golge' if mod == 'golge' else 'hazir'), None
        if liste and mod == 'canli':
            K = _kaliplar()
            dosya = f'sampiyon-{hafta}-{random.randrange(10 ** 6):06d}.jpg'
            K.sampiyon_gorseli([tuple(x) for x in liste], K.MEDYA / dosya)
            if foto:
                foto(K.MEDYA / dosya, '🏆 Haftanın şampiyonları story\'si 09:30\'da paylaşılacak:\n'
                     + '\n'.join(f'{i + 1}. @{u} ({p} puan, {d} doğru)' for i, (u, p, d) in enumerate(liste)))
        c.execute('INSERT INTO ig.sampiyon (hafta, mod, liste, durum, dosya) VALUES (%s,%s,%s,%s,%s)',
                  (hafta, mod, Jsonb(liste), durum, dosya)); c.commit()
        return durum
    if mod == 'canli' and k['durum'] == 'hazir' and (simdi.hour, simdi.minute) >= (9, 30) and ig is not None:
        c.execute("UPDATE ig.sampiyon SET durum = 'paylasildi' WHERE hafta = %s AND mod = %s", (hafta, mod)); c.commit()
        try:   # hata olursa tekrar denenmez (çift paylaşım riski) — eskisiyle aynı
            mid, _ = ig.yayinla({'media_type': 'STORIES', 'image_url': f'https://{ayar.ALAN}/ig/{k["dosya"]}'})
            c.execute('UPDATE ig.sampiyon SET ig_medya_id = %s WHERE hafta = %s AND mod = %s', (mid, hafta, mod)); c.commit()
            bildir('🏆 Şampiyonlar story\'si paylaşıldı (' + ', '.join('@' + x[0] for x in k['liste']) + ').')
            return 'paylasildi'
        except Exception as e:
            c.execute("UPDATE ig.sampiyon SET durum = 'hata' WHERE hafta = %s AND mod = %s", (hafta, mod)); c.commit()
            bildir(f'⚠️ Şampiyonlar story\'si paylaşılamadı: {str(e)[:200]}')
            return 'hata'
    return None
