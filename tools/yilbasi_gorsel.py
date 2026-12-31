#!/usr/bin/env python3
"""Yılbaşı hikâye görselleri (1080x1920) -> instagram/story/yilbasi-*.png
1) Yılbaşı Yarışı: 31 Aralık 23:00, ilk 3'e 2027/1000/500 altın + 2027 rozeti
2) Yılbaşı fırsatı: 30 Aralık - 1 Ocak, altın paketlerinde +%50
Instagram arayüzü üstte ~250 px, altta ~320 px'i kapatır; önemli yazılar bu bölgelerin dışında."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import magaza_gorsel as mg
import story_gorsel as sg
from PIL import Image, ImageDraw

W, H = mg.W, mg.H
f = mg.f
CIKTI = os.path.join(mg.KOK, 'instagram', 'story')


def konfeti(im, n=140, tohum=7):
    r = random.Random(tohum)
    d = ImageDraw.Draw(im)
    renk = [mg.GOLD, mg.GOLD2, (46, 196, 182), (255, 122, 89), (255, 255, 255)]
    for _ in range(n):
        y = r.choice([r.randint(0, 230), r.randint(230, 640), r.randint(1620, 1760)])
        x = r.choice([r.randint(0, 150), r.randint(W - 150, W)]) if 230 <= y <= 640 else r.randint(0, W)
        w, h = r.randint(6, 14), r.randint(14, 26)
        d.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=r.choice(renk))


def kart(im, d, y, sol, sag, alt=None, vurgu=False, emj=None):
    d.rounded_rectangle([110, y, W - 110, y + 128], radius=34,
                        fill=(40, 70, 130) if vurgu else (18, 48, 95), outline=mg.GOLD if vurgu else (52, 92, 160), width=3 if vurgu else 2)
    x = 160
    if emj:
        e = mg.emoji(emj, 60); im.paste(e, (150, y + 34), e); x = 230
    d.text((x, y + 64), sol, font=f(46), fill=(255, 255, 255), anchor='lm')
    if alt:
        d.text((W - 160, y + 46), sag, font=f(44), fill=mg.GOLD2, anchor='rm')
        d.text((W - 160, y + 92), alt, font=f(24), fill=(210, 222, 240), anchor='rm')
    else:
        d.text((W - 160, y + 64), sag, font=f(46), fill=mg.GOLD2, anchor='rm')


def yaris():
    im = mg.arka(); konfeti(im)
    sg.logo_bant(im)
    d = ImageDraw.Draw(im)
    mg.rozet(im, 'BU GECE · 23:00', W / 2, 250, renk=(46, 196, 182), yazi=(255, 255, 255), boy=34)
    mg.baslik(im, 'Yılbaşı', 'Yarışı', y=330, boy=120)
    d.text((W / 2, 670), 'Yılın son bulmacası, herkes aynı anda', font=f(36), fill=(220, 230, 245), anchor='mm')
    kart(im, d, 740, '1.', '2027 altın', vurgu=True, emj='🥇')
    kart(im, d, 884, '2.', '1000 altın', emj='🥈')
    kart(im, d, 1028, '3.', '500 altın', emj='🥉')
    kart(im, d, 1172, 'Bitiren herkes', '100 altın', alt='+ 2027 rozeti')
    d.text((W / 2, 1355), 'Arkadaşını davet et: ona 300, sana 600 altın', font=f(38), fill=mg.GOLD2, anchor='mm')
    sg.cta(im, y=1415, metin='Yarışa katıl')
    return im


def firsat():
    im = mg.arka(); konfeti(im, tohum=11)
    sg.logo_bant(im)
    d = ImageDraw.Draw(im)
    mg.rozet(im, '30 ARALIK – 1 OCAK', W / 2, 250, renk=(255, 122, 89), yazi=(255, 255, 255), boy=34)
    mg.baslik(im, 'Yılbaşı', 'fırsatı', y=330, boy=120)
    d.text((W / 2, 690), 'Tüm altın paketlerinde', font=f(44), fill=(255, 255, 255), anchor='mm')
    d.text((W / 2, 850), '+%50', font=f(230), fill=mg.GOLD2, anchor='mm')
    d.text((W / 2, 1010), 'ek altın', font=f(56), fill=(255, 255, 255), anchor='mm')
    e = mg.emoji('🎁', 150); im.paste(e, (int(W / 2 - 75), 1080), e)
    d.text((W / 2, 1300), 'Yılbaşı Yarışı öncesi ipuçlarını doldur!', font=f(36), fill=(220, 230, 245), anchor='mm')
    sg.cta(im, y=1400, metin='Harfingo’yu aç')
    return im


def main():
    for ad, fn in (('yilbasi-yarisi', yaris), ('yilbasi-firsati', firsat)):
        fn().convert('RGB').save(os.path.join(CIKTI, ad + '.png'))
        print(ad)


if __name__ == '__main__':
    main()
