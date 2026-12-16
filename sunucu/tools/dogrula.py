#!/usr/bin/env python3
"""levels.json doğrulayıcı. Uygulamadaki ContentService._parse ile aynı kuralları uygular.
Kullanım: dogrula.py YENI.json [YAYINDAKI.json]   — sorun yoksa 0, varsa 1 ile çıkar."""
import json, sys
from collections import Counter

def can_form(word, letters):
    c = Counter(letters)
    for ch in word:
        if c[ch] == 0:
            return False
        c[ch] -= 1
    return True

def level(r, where):
    letters, w, h = r[0], int(r[1]), int(r[2])
    if not isinstance(letters, str) or not letters or w <= 0 or h <= 0 or w > 20 or h > 20:
        raise ValueError(f'{where}: harfler/boyut hatalı')
    grid = r[3]
    if not grid:
        raise ValueError(f'{where}: ızgara boş')
    for p in grid:
        word, x, y, v = p[0], int(p[1]), int(p[2]), p[3] is True
        if not can_form(word, letters):
            raise ValueError(f'{where}: "{word}" kelimesi "{letters}" harflerinden yazılamıyor')
        if x < 0 or y < 0 or (y + len(word) > h if v else x + len(word) > w):
            raise ValueError(f'{where}: "{word}" ızgaraya sığmıyor')
        if len(word) < 4:   # oyun 4 harften kısa kelimeyi kabul etmez → bölüm bitirilemez
            raise ValueError(f'{where}: "{word}" 4 harften kısa; oyunda yazılamaz')
    hucre = {}
    for p in grid:
        word, x, y, v = p[0], int(p[1]), int(p[2]), p[3] is True
        for i, ch in enumerate(word):
            k = (x, y + i) if v else (x + i, y)
            if hucre.setdefault(k, ch) != ch:
                raise ValueError(f'{where}: "{word}" kesişimde başka harfle çakışıyor')
    kel = [p[0] for p in grid]
    if len(kel) != len(set(kel)):
        raise ValueError(f'{where}: ızgarada aynı kelime iki kez var')
    [str(b) for b in r[4]]

def check(doc):
    if int(doc['format']) != 1:
        raise ValueError('format 1 değil')
    for k in ('version', 'hash'):
        if not str(doc.get(k, '')):
            raise ValueError(f'{k} alanı boş')
    seen, n = set(), 0
    for plate, tiers in doc['levelTiers'].items():
        int(plate)
        if not tiers:
            raise ValueError(f'il {plate}: seviye grubu yok')
        for t, lst in enumerate(tiers):
            if not lst:
                raise ValueError(f'il {plate} grup {t}: boş')
            for i, r in enumerate(lst):
                level(r, f'il {plate} grup {t} sıra {i}')
                lid = r[6] if len(r) > 6 and isinstance(r[6], str) and r[6] else f'{plate}.{t}.{i}'
                if lid in seen:
                    raise ValueError(f'kimlik tekrarlanıyor: {lid}')
                seen.add(lid)
                n += 1
    missing = [p for p in range(1, 82) if str(p) not in doc['levelTiers']]
    if missing:
        raise ValueError(f'eksik iller: {missing}')
    for plate, lst in doc['dailyCity'].items():
        int(plate)
        for i, r in enumerate(lst):
            level(r, f'günlük il {plate} sıra {i}')
    if not doc['dailyData']:
        raise ValueError('günlük bulmaca yok')
    for i, r in enumerate(doc['dailyData']):
        level(r, f'günlük bulmaca {i}')
    words = {str(w) for w in doc['dictionary']}
    if len(words) < 500:
        raise ValueError(f'sözlük çok küçük ({len(words)})')
    for k, lo, hi in (('wordle', 4, 8), ('duello', 5, 6)):
        if k in doc:
            havuz = doc[k]
            assert isinstance(havuz, list) and len(havuz) >= 200, f'{k}: en az 200 kelimelik liste olmalı'
            disari = [w for w in havuz if not (isinstance(w, str) and lo <= len(w) <= hi and w in words)]
            if disari:
                raise ValueError(f'{k}: sözlükte olmayan ya da {lo}-{hi} harf dışı kelimeler: {disari[:5]}')
    return n, len(doc['dailyData']), len(words)

if __name__ == '__main__':
    try:
        doc = json.load(open(sys.argv[1], encoding='utf-8'))
        n, d, w = check(doc)
        if len(sys.argv) > 2:
            try:
                old = json.load(open(sys.argv[2], encoding='utf-8'))
                if old.get('hash') != doc.get('hash') and str(old.get('version')) == str(doc.get('version')):
                    raise ValueError('içerik değişmiş ama "version" aynı kalmış; uygulamalar yeni içeriği indirmez')
            except FileNotFoundError:
                pass
        print(f'geçerli: sürüm {doc["version"]}, {n} seviye, {d} günlük, {w} kelime')
    except Exception as e:
        print(f'GEÇERSİZ İÇERİK: {e}')
        sys.exit(1)
