#!/usr/bin/env python3
"""Play Store'a çıkış paylaşımları -> instagram/yayin/*.png
1) story-yayindayiz.png  (1080x1920) "Google Play'de yayında · Memleketin için oyna"
2) story-ilin-kacinci.png (1080x1920) 81 il yarışıyor, senin ilin kaçıncı?
3) gonderi-yayindayiz.png (1080x1350) akış gönderisi
Kullanım: python3 tools/yayin_gorsel.py <ham ekran görüntüleri klasörü>
Oyuncu adı içeren ekran kullanılmaz (harita ekranı). Instagram arayüzü üst ~250, alt ~320 px'i kapatır."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import magaza_gorsel as mg
import story_gorsel as sg
from PIL import Image, ImageDraw, ImageFilter

mg.HAM = sys.argv[1] if len(sys.argv) > 1 else 'ham'
W = mg.W
f = mg.f
CIKTI = os.path.join(mg.KOK, 'instagram', 'yayin')
os.makedirs(CIKTI, exist_ok=True)


def isik(im, n=90, tohum=3, alan=(0, 1920)):
    r = random.Random(tohum)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = r.choice([r.randint(0, 150), r.randint(im.width - 150, im.width)]), r.randint(*alan)
        s = r.choice([3, 4, 5, 7])
        c = r.choice([mg.GOLD, mg.GOLD2, (255, 255, 255)])
        d.ellipse([x - s, y - s, x + s, y + s], fill=c)


def harf_karo(im, harfler, y, boy=110, bosluk=16):
    d = ImageDraw.Draw(im)
    top = len(harfler) * boy + (len(harfler) - 1) * bosluk
    x = (im.width - top) / 2
    for i, h in enumerate(harfler):
        x0 = x + i * (boy + bosluk)
        yy = y + (10 if i % 2 else 0)
        d.rounded_rectangle([x0 + 4, yy + 10, x0 + boy + 4, yy + boy + 10], radius=24, fill=(150, 104, 12))
        d.rounded_rectangle([x0, yy, x0 + boy, yy + boy], radius=24, fill=mg.CREAM)
        d.text((x0 + boy / 2, yy + boy / 2 + 4), h, font=f(int(boy * 0.62)), fill=mg.TILEINK, anchor='mm')


def cta(im, y, metin="Google Play'de hemen oyna", alt='Profildeki linkten indir · Ücretsiz'):
    d = ImageDraw.Draw(im)
    w = d.textlength(metin, font=f(44)) + 130
    cx = im.width / 2
    d.rounded_rectangle([cx - w / 2 + 5, y + 10, cx + w / 2 + 5, y + 110], radius=50, fill=(5, 18, 45))
    d.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + 100], radius=50, fill=mg.GOLD)
    d.polygon([(cx - w / 2 + 44, y + 30), (cx - w / 2 + 44, y + 70), (cx - w / 2 + 76, y + 50)], fill=mg.DEEP)
    d.text((cx + 24, y + 51), metin, font=f(44), fill=mg.DEEP, anchor='mm')
    d.text((cx, y + 150), alt, font=f(32), fill=(220, 230, 245), anchor='mm')


def yayindayiz():
    im = mg.arka(); isik(im, alan=(200, 700))
    sg.logo_bant(im, y=200)
    mg.rozet(im, "GOOGLE PLAY'DE YAYINDA", W / 2, 270, renk=mg.TQ, yazi=(255, 255, 255), boy=36, emj='🎉')
    harf_karo(im, 'HARFİNGO', 380, boy=104, bosluk=12)
    mg.baslik(im, 'Memleketin için', 'oyna!', y=540, boy=104)
    im = mg.telefon(im, mg.telefon_ham('harita.jpg'), ust=860, gen=600)
    # telefonun alt kısmını koyulaştır, CTA okunsun
    sis = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sis)
    for y in range(1150, 1920):
        sd.line([(0, y), (W, y)], fill=(10, 31, 68, min(250, int((y - 1150) * 1.4))))
    im = Image.alpha_composite(im.convert('RGBA'), sis).convert('RGB')
    d = ImageDraw.Draw(im)
    d.text((W / 2, 1370), '81 il kelimelerle yarışıyor', font=f(44), fill=(255, 255, 255), anchor='mm')
    cta(im, 1430)
    return im


PLAKA = ['01', '06', '07', '16', '21', '25', '27', '34', '35', '38', '42', '55', '61', '65']


def ilin_kacinci():
    im = mg.arka(); isik(im, tohum=9, alan=(200, 560))
    sg.logo_bant(im, y=200)
    mg.rozet(im, 'ARTIK HERKESE AÇIK', W / 2, 270, emj='🔓')
    mg.baslik(im, 'Senin ilin', 'kaçıncı?', y=380, boy=120)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 700), 'Bulduğun her kelime memleketine puan yazar', font=f(34), fill=(220, 230, 245), anchor='mm')
    # plaka rozetleri ızgarası
    bw, bh, gx, gy = 196, 92, 24, 26
    sut = 4
    x0 = (W - (sut * bw + (sut - 1) * gx)) / 2
    for i, p in enumerate(PLAKA[:12]):
        r, c = divmod(i, sut)
        x, y = x0 + c * (bw + gx), 790 + r * (bh + gy)
        d.rounded_rectangle([x + 3, y + 6, x + bw + 3, y + bh + 6], radius=16, fill=(5, 18, 45))
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=16, fill=(255, 255, 255), outline=(20, 20, 20), width=4)
        d.rounded_rectangle([x + 4, y + 4, x + 44, y + bh - 4], radius=10, fill=(0, 61, 165))
        d.text((x + 24, y + bh - 22), 'TR', font=f(18), fill=(255, 255, 255), anchor='mm')
        d.text((x + 44 + (bw - 44) / 2, y + bh / 2 + 3), p, font=f(50), fill=(20, 20, 20), anchor='mm')
    d.text((W / 2, 1180), '… ve 69 il daha', font=f(34), fill=mg.GOLD2, anchor='mm')
    kutu = [(110, 1240, W - 110, 1400)]
    for b in kutu:
        d.rounded_rectangle(b, radius=36, fill=(18, 48, 95), outline=mg.GOLD, width=3)
    im.paste(e := mg.emoji('🏁', 64), (150, 1286), e)
    d.text((240, 1290), 'Her akşam 21:00', font=f(44), fill=(255, 255, 255), anchor='lm')
    d.text((240, 1350), 'iller arası canlı yarış', font=f(34), fill=mg.GOLD2, anchor='lm')
    cta(im, 1440, metin='İlin için hemen oyna')
    return im


def gonderi():
    W2, H2 = 1080, 1350
    tam = mg.arka()
    im = tam.crop((0, 0, W2, H2)).copy(); isik(im, n=70, tohum=21, alan=(60, 520))
    d = ImageDraw.Draw(im)
    mg.rozet(im, "GOOGLE PLAY'DE YAYINDA", W2 / 2, 70, renk=mg.TQ, yazi=(255, 255, 255), boy=34, emj='🎉')
    harf_karo(im, 'HARFİNGO', 170, boy=100, bosluk=12)
    d.text((W2 / 2, 360), 'Türkiye’nin memleket kelime oyunu', font=f(40), fill=(255, 255, 255), anchor='mm')
    satir = [('🗺️', '81 ili kelimelerle gez'), ('⚔️', 'Puanların memleketine yazılsın'),
             ('🏁', 'Her akşam 21:00 canlı yarış'), ('🧩', 'Günlük bulmaca ve şifre')]
    y = 450
    for emj, t in satir:
        d.rounded_rectangle([130, y, W2 - 130, y + 112], radius=32, fill=(18, 48, 95), outline=(52, 92, 160), width=2)
        im.paste(e := mg.emoji(emj, 58), (170, y + 27), e)
        d.text((250, y + 57), t, font=f(40), fill=(255, 255, 255), anchor='lm')
        y += 150
    cta(im, 1090, alt='“Harfingo” diye arat · Ücretsiz')
    return im


if __name__ == '__main__':
    for ad, fn in [('story-yayindayiz', yayindayiz), ('story-ilin-kacinci', ilin_kacinci), ('gonderi-yayindayiz', gonderi)]:
        p = os.path.join(CIKTI, ad + '.png'); fn().save(p, optimize=False); print(p)
