#!/usr/bin/env python3
"""Kış Turu (5-25 Ocak 2027) hikâyeleri -> instagram/kis-turu/*.png (1080x1920)
1) story-yarin.png   "Yarın başlıyor" (4 Ocak)
2) story-basladi.png "Kış Turu başladı, ilk durak Kars" (5 Ocak)
Instagram arayüzü üst ~250, alt ~320 px'i kapatır; içerik 250-1600 arasında."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import magaza_gorsel as mg
import story_gorsel as sg
from yayin_gorsel import cta
from PIL import Image, ImageDraw

W = mg.W
f = mg.f
CIKTI = os.path.join(mg.KOK, 'instagram', 'kis-turu')
os.makedirs(CIKTI, exist_ok=True)
ROTA = ['Kars', 'Ardahan', 'Ağrı', 'Van', 'Bitlis', 'Muş', 'Hakkari', 'Bingöl', 'Tunceli', 'Erzincan', 'Bayburt',
        'Gümüşhane', 'Artvin', 'Rize', 'Sivas', 'Kayseri', 'Kastamonu', 'Bolu', 'Bursa', 'Yozgat', 'Erzurum']


def kis_arka():
    im = Image.new('RGB', (W, 1920))
    d = ImageDraw.Draw(im)
    for y in range(1920):
        t = y / 1919
        d.line([(0, y), (W, y)], fill=(int(47 - 36 * t), int(123 - 81 * t), int(208 - 123 * t)))
    r = random.Random(27)
    for _ in range(170):   # kar taneleri
        x, y, s = r.randint(0, W), r.randint(0, 1920), r.choice([2, 3, 3, 4, 6])
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255))
    # alt kısımda kar tepeleri
    for i, (cx, ry, renk) in enumerate([(200, 260, (225, 238, 250)), (760, 320, (240, 247, 255)), (1100, 240, (215, 232, 248))]):
        d.ellipse([cx - 520, 1880 - ry * 0.55, cx + 520, 1880 + ry], fill=renk)
    d.rectangle([0, 1880, W, 1920], fill=(240, 247, 255))
    return im


def rota(im, y, aktif=0):
    """21 durak: 3 satır x 7 küçük kutu, ilki (Kars) vurgulu."""
    d = ImageDraw.Draw(im)
    bw, bh, gx, gy, sut = 132, 56, 10, 12, 7
    x0 = (W - (sut * bw + (sut - 1) * gx)) / 2
    for i, ad in enumerate(ROTA):
        r, c = divmod(i, sut)
        x, yy = x0 + c * (bw + gx), y + r * (bh + gy)
        son = i == len(ROTA) - 1
        dolgu = mg.GOLD if i == aktif else ((255, 255, 255) if not son else (255, 236, 170))
        d.rounded_rectangle([x, yy, x + bw, yy + bh], radius=14, fill=dolgu, outline=(11, 42, 85), width=2)
        d.text((x + bw / 2, yy + bh / 2 + 2), ad, font=f(19 if len(ad) > 8 else (22 if len(ad) > 6 else 25)),
               fill=mg.DEEP, anchor='mm')


def odul_satiri(im, y, emj, ust, alt):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([110, y, W - 110, y + 124], radius=32, fill=(11, 42, 85), outline=mg.GOLD, width=3)
    e = mg.emoji(emj, 60)
    im.paste(e, (150, y + 32), e)
    d.text((240, y + 40), ust, font=f(40), fill=(255, 255, 255), anchor='lm')
    d.text((240, y + 90), alt, font=f(30), fill=mg.GOLD2, anchor='lm')


def yarin():
    im = kis_arka()
    sg.logo_bant(im, y=200)
    mg.rozet(im, 'YARIN BAŞLIYOR · 5 OCAK', W / 2, 272, renk=(255, 255, 255), yazi=mg.DEEP, boy=36, emj='❄️')
    mg.baslik(im, 'Harfingo', 'Kış Turu', y=370, boy=124)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 690), "21 gün · 21 karlı şehir · Kars'tan Erzurum'a", font=f(38), fill=(255, 255, 255), anchor='mm')
    rota(im, 760, aktif=-1)
    odul_satiri(im, 1000, '🎁', 'Her gün bir kutu', 'Bir bölüm bitir, kutunu aç')
    odul_satiri(im, 1144, '🏆', '21 kutunun hepsi = 200 altın', 've Kış Gezgini rozeti')
    cta(im, 1330, metin="Google Play'de ücretsiz")
    return im


def basladi():
    im = kis_arka()
    sg.logo_bant(im, y=200)
    mg.rozet(im, 'KIŞ TURU BAŞLADI', W / 2, 272, renk=mg.GOLD, yazi=mg.DEEP, boy=38, emj='⛄')
    mg.baslik(im, 'İlk durak:', 'KARS', y=370, boy=130)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 700), 'Bugün bir bölüm bitir, 1. kutunu aç!', font=f(40), fill=(255, 255, 255), anchor='mm')
    rota(im, 770, aktif=0)
    odul_satiri(im, 1010, '🔑', 'Kod: KIS', 'Ayarlar › Kod gir · 50 altın hediye')
    odul_satiri(im, 1154, '👥', 'Arkadaşını getir', 'Kodunla gelen her arkadaş = altın')
    cta(im, 1340, metin='Hemen katıl')
    return im


if __name__ == '__main__':
    for ad, fn in (('story-yarin', yarin), ('story-basladi', basladi)):
        p = os.path.join(CIKTI, ad + '.png')
        fn().save(p, optimize=True)
        print(p)
