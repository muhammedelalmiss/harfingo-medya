"""Yılbaşı Takvimi duyuru story'si (1080x1920) → etkinlik/yilbasi-takvim-story.jpg"""
import math, random, sys
from PIL import Image, ImageDraw
from common import *
from v2 import base, brand, badge, wrap

im = base(1920).convert('RGBA'); d = ImageDraw.Draw(im, 'RGBA')
r = random.Random(4)
for _ in range(160):   # kar taneleri
    x, y, k = r.randint(0, 1080), r.randint(0, 1920), r.choice((3, 4, 5, 7))
    d.ellipse([x - k, y - k, x + k, y + k], fill=(255, 255, 255, r.randint(60, 190)))
brand(im, d, 110)
badge(d, 540, 250, 'YENİ ETKİNLİK', fill=(200, 30, 50), tcol=(255, 255, 255), size=34)
text_center(d, 540, 350, 'YILBAŞI', 150, (255, 215, 106), stroke=6, stroke_fill=(90, 20, 0))
text_center(d, 540, 520, 'TAKVİMİ', 150, (255, 255, 255), stroke=6, stroke_fill=(20, 10, 40))
text_center(d, 540, 710, '20 – 31 Aralık · her gün bir hediye kutusu', 44, (255, 255, 255))
# 12 kutu
x0, y0, s, g = 195, 820, 150, 30
for i in range(12):
    cx = x0 + (i % 4) * (s + g) + s / 2; cy = y0 + (i // 4) * (s + g) + s / 2
    son = i == 11
    renk = (242, 182, 50) if i == 0 else ((200, 30, 50) if son else (21, 85, 63))
    d.rounded_rectangle([cx - s / 2, cy - s / 2 + 8, cx + s / 2, cy + s / 2 + 8], 26, fill=(0, 0, 0, 90))
    d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], 26, fill=renk + (255,))
    d.rectangle([cx - 10, cy - s / 2, cx + 10, cy + s / 2], fill=(255, 230, 150, 200))
    d.rectangle([cx - s / 2, cy - 10, cx + s / 2, cy + 10], fill=(255, 230, 150, 200))
    text_center(d, cx, cy - 40, str(i + 20) if not son else '31', 58, (255, 255, 255), stroke=4, stroke_fill=(0, 0, 0))
y = 1380
for satir in ('Kaçırılan kutu geri gelmez!', 'Hepsini toplayana 31 Aralık\'ta +1000 altın!'):
    text_center(d, 540, y, satir, 46, (255, 215, 106) if '1000' in satir else (255, 255, 255)); y += 72
d.rounded_rectangle([110, 1560, 970, 1730], 40, fill=(255, 255, 255, 240))
text_center(d, 540, 1585, 'Hediye kodu (Ayarlar > Kod gir)', 36, (90, 90, 110))
text_center(d, 540, 1632, 'YILBASI  ·  150 altın', 62, (200, 30, 50))
text_center(d, 540, 1770, 'Harfingo\'yu güncelle, takvim ana sayfada!', 38, (255, 255, 255))
im.convert('RGB').save(sys.argv[1] if len(sys.argv) > 1 else '../etkinlik/yilbasi-takvim-story.jpg', quality=92)
