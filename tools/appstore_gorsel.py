#!/usr/bin/env python3
"""App Store iPhone ekran görüntüleri (6.9": 1290x2796) -> appstore/ss/iphone-1..8.png
Play görsellerinin (magaza_gorsel.py) aynı tasarımı; iPhone'un uzun ekran oranına göre yerleşim.
Tuval 1080 genişlikte çizilir (aynı yazı/ölçüler), sonra 1290x2796'ya büyütülür."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import magaza_gorsel as mg
from PIL import Image

mg.HAM = sys.argv[1] if len(sys.argv) > 1 else 'ham'
CW, CH = 1080, round(2796 * 1080 / 1290)   # 1080 x 2341
mg.W, mg.H = CW, CH
CIKTI = os.path.join(mg.KOK, 'appstore', 'ss')
os.makedirs(CIKTI, exist_ok=True)
_tel = mg.telefon
def telefon(im, ekran, ust=380, gen=900, **k):
    return _tel(im, ekran, ust=ust, gen=gen, **k)
mg.telefon = telefon

def ekran(ust, alt, ekr, rozet=None):
    im = mg.arka(); mg.baslik(im, ust, alt, y=110, boy=84)
    im = telefon(im, ekr)
    if rozet: mg.rozet(im, rozet[0], CW / 2, CH - 230, renk=mg.TQ, yazi=(255, 255, 255), boy=36, emj=rozet[1])
    return im

def memleket():
    """Play'deki Memleket Savaşı kartı 1920 boyunda tasarlandı: o boyda çizip uzun tuvale yumuşak kenarla ortalanır."""
    from PIL import ImageDraw, ImageFilter
    mg.W, mg.H = CW, 1920
    kart = mg.memleket().convert('RGBA')
    mg.W, mg.H = CW, CH
    m = Image.new('L', kart.size, 255); d = ImageDraw.Draw(m)
    for i in range(140):
        a = int(255 * i / 140); d.line([(0, i), (CW, i)], fill=a); d.line([(0, 1919 - i), (CW, 1919 - i)], fill=a)
    kart.putalpha(m)
    im = mg.arka().convert('RGBA'); im.alpha_composite(kart, (0, (CH - 1920) // 2 + 40))
    return im.convert('RGB')

def main():
    s = [memleket(),
         ekran("Harfingo'da her gün", 'yepyeni oyunlar', mg.ana_temiz(), ('Akşam Yarışı her gün 21:00', '🏁')),
         ekran('Kelime kelime', '81 ili gez', mg.telefon_ham('harita.jpg'), ('81 il, yüzlerce bölüm', '🗺️')),
         ekran('Türkiye ne diyor?', 'Tahmin et, bil!', mg.telefon_ham('tnd.jpg', 110, 1900)),
         ekran('Haftanın Şifresi', 'harf harf çöz', mg.telefon_ham('sifre.jpg')),
         ekran('Her ilden bir kart', 'albümünü tamamla', mg.telefon_ham('kartlar.jpg')),
         ekran('Parmağını kaydır,', 'kelimeyi yakala', mg.eski_cerceve('oyun-ekrani.png')),
         ekran('Her sabah', 'yeni bir kelime', mg.eski_cerceve('gunun-kelimesi.png'))]
    for i, im in enumerate(s, 1):
        im.convert('RGB').resize((1290, 2796), Image.LANCZOS).save(os.path.join(CIKTI, f'iphone-{i}.png'), optimize=False)
    print(len(s), 'görüntü:', CIKTI)

if __name__ == '__main__':
    main()
