#!/usr/bin/env python3
"""Kelime Tahmin (wordle) ve Düello (duello) cevap havuzlarını levels.json'a yazar.

Uygulama bu alanlar yoksa cevabı kendi içindeki büyük sözlükten seçer; orada çok az bilinen kelimeler de var.
Havuza yalnız sunucu sözlüğündeki, Türkçe metinlerde yeterince sık geçen (bilinirlik, kelime_puanlari.json),
izgaraya_girmez listesinde olmayan ve il adı olmayan kelimeler girer. Tahmin edilen kelimelerin geçerliliği
yine tüm sözlükle kontrol edilir; havuz yalnız cevapları belirler.

  kelime_havuzu.py levels.json            (yerinde günceller; sıra: sözlükten sonra wordle, duello)
"""
import json
import sys
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
ESIK = {'wordle': (3.4, 4, 8), 'duello': (3.8, 5, 6)}  # bilinirlik eşiği, en kısa, en uzun (uygulamanın sınırları)


def havuzlar(doc):
    k = json.load(open(KLASOR / 'kelime_kurallari.json', encoding='utf-8'))
    p = json.load(open(KLASOR / 'kelime_puanlari.json', encoding='utf-8'))
    tr = str.maketrans({'i': 'İ', 'ı': 'I'})
    iller = {v.translate(tr).upper() for v in json.load(open(KLASOR / 'iller.json', encoding='utf-8')).values()}
    yasak = set(k['izgaraya_girmez']) | iller
    sozluk = sorted(set(doc['dictionary']))
    return {ad: [w for w in sozluk if lo <= len(w) <= hi and w not in yasak and p.get(w, 0.0) >= e]
            for ad, (e, lo, hi) in ESIK.items()}


def main():
    yol = sys.argv[1]
    doc = json.load(open(yol, encoding='utf-8'))
    h = havuzlar(doc)
    out = {k: v for k, v in doc.items() if k not in ESIK}
    out.update(h)
    open(yol, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    for ad, v in h.items():
        print(ad, len(v), {n: sum(len(w) == n for w in v) for n in range(ESIK[ad][1], ESIK[ad][2] + 1)})


if __name__ == '__main__':
    main()
