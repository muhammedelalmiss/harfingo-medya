#!/usr/bin/env python3
"""Play Store öne çıkan görsel (1024x500) -> play/feature1024x500.png
Sol: logo + Harfingo yazısı (eski görselden), slogan ve özellik rozetleri. Sağ: oyundaki Yapboz il resimlerinden 6'sı.
Kullanım: python3 tools/one_cikan_gorsel.py <Harfingo-Flutter/harfingo/assets/yapboz> <eski görsel>"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

YAP, ESKI = sys.argv[1], sys.argv[2]
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
W, H = 1024, 500
BOLD = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
f = lambda s: ImageFont.truetype(BOLD, s)
DEEP, GOLD, GOLD2 = (10, 31, 68), (242, 182, 50), (255, 215, 106)

eski = Image.open(ESKI).convert('RGB')
im = Image.new('RGB', (W, H))
d = ImageDraw.Draw(im)
for y in range(H):   # eski görseldeki gibi hafif dikey geçiş + nokta deseni
    k = y / H
    d.line([(0, y), (W, y)], fill=(int(17 + 3 * k), int(50 + 8 * k), int(104 + 12 * k)))
for y in range(16, H, 32):
    for x in range(16, W, 32):
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(36, 69, 125))
# logo + "Harfingo" yazısını eski görselden maskeyle al (arka plan ve noktalar hariç)
kes = eski.crop((185, 66, 590, 220))   # yalnız 'Harfingo' yazısı; ikon aşağıda logo.png'den
m = Image.new('L', kes.size, 0); mp = m.load(); kp = kes.load()
for yy in range(kes.height):
    for xx in range(kes.width):
        r, g, b_ = kp[xx, yy]
        mp[xx, yy] = 255 if abs(r - 18) + abs(g - 52) + abs(b_ - 107) > 70 else 0
m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
im.paste(kes, (185, 66), m)
logo = Image.open(os.path.join(YAP, '..', 'logo.png')).convert('RGBA').resize((132, 132), Image.LANCZOS)
gl = Image.new('RGBA', (172, 172), (0, 0, 0, 0)); gl.paste((0, 0, 0, 110), (20, 28), logo.getchannel('A'))
im = im.convert('RGBA'); im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(9)), (24, 58)); im.alpha_composite(logo, (44, 78)); im = im.convert('RGB')
d = ImageDraw.Draw(im)
d.text((52, 248), 'Türkiye’yi kelimelerle gez', font=f(40), fill=(255, 255, 255))
d.text((52, 300), 'Memleketin için yarış!', font=f(40), fill=GOLD2)
x = 52
for t in ('81 il', '4.000+ bölüm', 'Her gün yeni oyun'):
    w = d.textlength(t, font=f(24)) + 36
    d.rounded_rectangle([x, 378, x + w, 424], radius=23, fill=None, outline=GOLD, width=3)
    d.text((x + w / 2, 401), t, font=f(24), fill=(255, 255, 255), anchor='mm')
    x += w + 14
# sağ: 2x3 il resimleri, hafif eğik kartlar
base = im.convert('RGBA')
iller = ['34', '50', '07', '61', '47', '65']
s, g = 132, 14
x0, y0 = W - 2 * s - g - 34, (H - 3 * s - 2 * g) // 2
for i, p in enumerate(iller):
    r, c = divmod(i, 2)
    res = Image.open(os.path.join(YAP, f'{p}.jpg')).convert('RGB').resize((s, s), Image.LANCZOS)
    kart = Image.new('RGBA', (s + 10, s + 10), (0, 0, 0, 0))
    ImageDraw.Draw(kart).rounded_rectangle([0, 0, s + 9, s + 9], radius=20, fill=(255, 255, 255, 255))
    m = Image.new('L', (s, s), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, s - 1, s - 1], radius=16, fill=255)
    kart.paste(res, (5, 5), m)
    aci = (-3, 2.5, 2, -2.5, -2, 3)[i]
    kart = kart.rotate(aci, resample=Image.BICUBIC, expand=True)
    golge = Image.new('RGBA', (kart.width + 40, kart.height + 40), (0, 0, 0, 0))
    golge.paste((0, 0, 0, 120), (20, 28), kart.getchannel('A'))
    px, py = x0 + c * (s + g) - (kart.width - s) // 2, y0 + r * (s + g) - (kart.height - s) // 2
    base.alpha_composite(golge.filter(ImageFilter.GaussianBlur(10)), (px - 20, py - 20))
    base.alpha_composite(kart, (px, py))
base.convert('RGB').save(os.path.join(KOK, 'play', 'feature1024x500.png'))
print('ok')
