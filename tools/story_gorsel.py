#!/usr/bin/env python3
"""Instagram hikâye görselleri (1080x1920) -> instagram/story/*.png
1) Genel tanıtım: "Her gün yeni bir oyun" + haftanın akışı
2-3) Günün özelliği: Türkiye Ne Diyor? ve Haftanın Şifresi (gerçek ekran görüntüsüyle)
Kullanım: python3 tools/story_gorsel.py <ham ekran görüntüleri klasörü>
Instagram arayüzü üstte ~250 px, altta ~320 px'i kapatır; önemli yazılar bu bölgelerin dışında."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import magaza_gorsel as mg
from PIL import Image, ImageDraw

HAM = sys.argv[1] if len(sys.argv) > 1 else 'ham'
mg.HAM = HAM
CIKTI = os.path.join(mg.KOK, 'instagram', 'story')
os.makedirs(CIKTI, exist_ok=True)
W, H = mg.W, mg.H
f = mg.f


def logo_bant(im, y=150):
    d = ImageDraw.Draw(im)
    d.text((W / 2, y), 'HARFİNGO', font=f(40), fill=mg.GOLD2, anchor='mm')
    d.line([(W / 2 - 60, y + 34), (W / 2 + 60, y + 34)], fill=mg.GOLD, width=3)


def cta(im, y=1540, metin="Google Play'de ücretsiz"):
    d = ImageDraw.Draw(im)
    w = d.textlength(metin, font=f(40)) + 110
    d.rounded_rectangle([W / 2 - w / 2 + 4, y + 8, W / 2 + w / 2 + 4, y + 98], radius=45, fill=(5, 18, 45))
    d.rounded_rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 90], radius=45, fill=mg.GOLD)
    d.polygon([(W / 2 - w / 2 + 40, y + 28), (W / 2 - w / 2 + 40, y + 62), (W / 2 - w / 2 + 66, y + 45)], fill=mg.DEEP)
    d.text((W / 2 + 22, y + 46), metin, font=f(40), fill=mg.DEEP, anchor='mm')
    d.text((W / 2, y + 140), '“Harfingo” diye arat', font=f(30), fill=(220, 230, 245), anchor='mm')


def genel():
    im = mg.arka()
    logo_bant(im)
    mg.baslik(im, 'Her gün', 'yeni bir oyun!', y=240, boy=96)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 530), 'Türkiye’nin kelime oyunu', font=f(36), fill=(220, 230, 245), anchor='mm')
    akis = [('🗺️', 'Türkiye Turu', '81 ili kelimelerle gez'),
            ('⚔️', 'Memleket Savaşı', 'İlin için puan topla'),
            ('🗣️', 'Türkiye Ne Diyor?', '50 kişiye sorduk, sen bil'),
            ('🔑', 'Haftanın Şifresi', 'Her gün bir harf açılır'),
            ('🏁', 'Akşam Yarışı · 21:00', 'Herkes aynı bulmacada'),
            ('🧩', 'Türkiye Yapbozu', 'Her ilden bir parça')]
    y = 600
    for emj, ad, alt in akis:
        d.rounded_rectangle([90, y, W - 90, y + 132], radius=34, fill=(18, 48, 95), outline=(52, 92, 160), width=2)
        e = mg.emoji(emj, 64); im.paste(e, (128, y + 34), e)
        d.text((232, y + 40), ad, font=f(40), fill=(255, 255, 255))
        d.text((232, y + 88), alt, font=f(28), fill=mg.GOLD2)
        y += 148
    cta(im, y=1500)
    return im


def gunun_ozelligi(rozet, baslik_ust, baslik_alt, ekran, ipucu):
    im = mg.arka()
    logo_bant(im)
    mg.rozet(im, rozet, W / 2, 210, renk=mg.TQ, yazi=(255, 255, 255), boy=34)
    mg.baslik(im, baslik_ust, baslik_alt, y=300, boy=84)
    # telefon: alt kısmı yazıların altında kalsın diye küçük ve ortada
    e = ekran
    im = mg.telefon(im, e, ust=540, gen=600)
    # alt bant: telefonun üstüne koyu geçiş + çağrı
    kat = Image.new('RGBA', (W, 560), (0, 0, 0, 0)); kd = ImageDraw.Draw(kat)
    for i in range(560):
        kd.line([(0, i), (W, i)], fill=(10, 31, 68, int(255 * min(1, i / 260))))
    base = im.convert('RGBA'); base.alpha_composite(kat, (0, H - 560)); im = base.convert('RGB')
    d = ImageDraw.Draw(im)
    d.text((W / 2, 1450), ipucu, font=f(34), fill=(255, 255, 255), anchor='mm')
    cta(im, y=1500, metin='Bugün sen de dene')
    return im


def main():
    s = {
        'story-1-her-gun-yeni-oyun.png': genel(),
        'story-2-turkiye-ne-diyor.png': gunun_ozelligi('BUGÜN DENE', 'Türkiye ne diyor?', '50 kişiye sorduk!',
                                                        mg.telefon_ham('tnd.jpg', 110, 1500), 'Altı cevabın hepsini bulabilir misin?'),
        'story-3-haftanin-sifresi.png': gunun_ozelligi('BUGÜN DENE', 'Haftanın Şifresi', 'her gün bir harf',
                                                        mg.telefon_ham('sifre.jpg', 420, 1900), 'Az harfle çözen çok kazanır!'),
    }
    for ad, im in s.items():
        assert im.size == (W, H)
        im.save(os.path.join(CIKTI, ad))
    print('ok', list(s))


if __name__ == '__main__':
    main()
