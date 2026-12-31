#!/usr/bin/env python3
"""ayarlar.json denetimi: yapı ve değer aralıkları. Sorun yoksa 0, varsa 1 ile çıkar."""
import json, sys
from datetime import date

KURAL = {
    ('etkinlik', 'altin_carpani'): (float, 1, 5),
    ('reklam', 'gecis_ilk_seviye'): (int, 0, 200),
    ('reklam', 'gecis_seviye_arasi'): (int, 1, 20),
    ('reklam', 'gecis_saniye'): (int, 30, 3600),
    ('reklam', 'odullu_gunluk'): (int, 0, 30),
    ('guncelleme', 'en_dusuk_kod'): (int, 0, 1000000),
    ('guncelleme', 'onerilen_kod'): (int, 0, 1000000),
    ('degerlendirme', 'seviye'): (int, 3, 1000),
}
try:
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    assert isinstance(d, dict), 'en üstte { } olmalı'
    for (a, b), (t, lo, hi) in KURAL.items():
        v = d.get(a, {}).get(b)
        if v is None:
            continue
        assert isinstance(v, (int, float)) and not isinstance(v, bool), f'{a}.{b} sayı olmalı'
        assert lo <= v <= hi, f'{a}.{b} {lo}-{hi} arasında olmalı (şu an {v})'
    for a, b in (('duyuru', 'bitis'), ('etkinlik', 'bitis')):
        v = d.get(a, {}).get(b, '')
        if v:
            date.fromisoformat(v)
    link = d.get('duyuru', {}).get('link', '')
    assert not link or link.startswith('https://') or link in ('harfingo://davet', 'harfingo://google', 'harfingo://kod'), \
        'duyuru.link https:// ile başlamalı ya da oyun içi pencere (harfingo://davet, google, kod) olmalı'
    print('ayarlar geçerli')
except Exception as e:
    print(f'GEÇERSİZ AYAR: {e}')
    sys.exit(1)
