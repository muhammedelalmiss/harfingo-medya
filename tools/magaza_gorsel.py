#!/usr/bin/env python3
"""Play Store telefon ekran görüntüleri (1080x1920, 8 adet) -> play/ss/ekran1-8.png

Kaynak ham ekran görüntüleri depoda tutulmaz (oyuncu adı içerebilir); yol 1. argüman:
  ham/ana.jpg harita.jpg kartlar.jpg tnd.jpg sifre.jpg  (1080x2340 telefon görüntüleri)
  ve play/kaynak/oyun-ekrani.png, gunun-kelimesi.png (eski mağaza görüntülerinden kırpılır).
Kurallar (Play): 9:16, 24-bit PNG (alfa yok), sıralama/indirim iddiası yok; ilk 3 görüntü en önemli.
"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HAM = sys.argv[1] if len(sys.argv) > 1 else 'ham'
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CIKTI = os.path.join(KOK, 'play', 'ss')
W, H = 1080, 1920
BOLD = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
NAVY, NAVY2, DEEP = (31, 77, 143), (17, 48, 100), (10, 31, 68)
GOLD, GOLD2, INK, TQ, CREAM, TILEINK = (242, 182, 50), (255, 215, 106), (248, 243, 230), (43, 179, 168), (251, 245, 232), (35, 32, 22)
f = lambda s: ImageFont.truetype(BOLD, s)


def arka():
    im = Image.new('RGB', (W, H), DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):  # dikey degrade
        k = y / H
        c = tuple(int(a + (b - a) * k) for a, b in zip(NAVY, DEEP))
        d.line([(0, y), (W, y)], fill=c)
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W / 2 - 560, 60, W / 2 + 560, 1150], fill=(60, 120, 200, 110))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(170))).convert('RGB')
    d = ImageDraw.Draw(im)
    for y in range(0, H + 60, 60):  # uygulamadaki nokta deseni
        for x in range((y // 60) % 2 * 30, W + 60, 60):
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(28, 66, 122) if (x // 60 + y // 60) % 2 else (24, 58, 110))
    return im


def emoji(ch, boy):
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=ImageFont.truetype(EMOJI, 109), embedded_color=True, anchor='mm')
    return im.crop(im.getbbox()).resize((boy, boy), Image.LANCZOS)


def baslik(im, ust, alt, y=70, boy=78):
    d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(((ust, (255, 255, 255)), (alt, GOLD2))):
        fs = boy
        while d.textlength(t, font=f(fs)) > W - 90: fs -= 2
        yy = y + i * (boy + 16)
        d.text((W / 2 + 3, yy + 5), t, font=f(fs), fill=(5, 18, 45), anchor='ma')
        d.text((W / 2, yy), t, font=f(fs), fill=c, anchor='ma')


def yuvarla(img, r):
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=r, fill=255)
    out = img.convert('RGBA'); out.putalpha(m); return out


def telefon(im, ekran, ust=330, gen=780, alt_bosluk=0, egim=0):
    """Ekranı ince çerçeveli, gölgeli bir telefon olarak yerleştirir (alt kenar tuvalden taşar)."""
    h = int(ekran.height * gen / ekran.width)
    e = ekran.resize((gen, h), Image.LANCZOS)
    pad = 18
    cer = Image.new('RGBA', (gen + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(cer).rounded_rectangle([0, 0, cer.width - 1, cer.height - 1], radius=70, fill=(12, 20, 38), outline=(120, 150, 200), width=3)
    cer.alpha_composite(yuvarla(e, 54), (pad, pad))
    if egim: cer = cer.rotate(egim, resample=Image.BICUBIC, expand=True)
    golge = Image.new('RGBA', (cer.width + 120, cer.height + 120), (0, 0, 0, 0))
    golge.paste((0, 0, 0, 150), (60, 80), cer.getchannel('A'))
    golge = golge.filter(ImageFilter.GaussianBlur(36))
    x = (W - cer.width) // 2
    base = im.convert('RGBA')
    base.alpha_composite(golge, (x - 60, ust - 50))
    base.alpha_composite(cer, (x, ust))
    return base.convert('RGB')


def rozet(im, metin, x, y, renk=GOLD, yazi=DEEP, boy=34, emj=None):
    d = ImageDraw.Draw(im)
    tw = d.textlength(metin, font=f(boy)); ew = boy + 12 if emj else 0
    w, h = tw + ew + 56, boy + 30
    d.rounded_rectangle([x - w / 2 + 3, y + 6, x + w / 2 + 3, y + h + 6], radius=h / 2, fill=(5, 18, 45))
    d.rounded_rectangle([x - w / 2, y, x + w / 2, y + h], radius=h / 2, fill=renk)
    if emj: im.paste(e := emoji(emj, boy + 4), (int(x - w / 2 + 26), int(y + (h - boy - 4) / 2)), e)
    d.text((x - w / 2 + 28 + ew + tw / 2, y + h / 2 + 1), metin, font=f(boy), fill=yazi, anchor='mm')


def telefon_ham(ad, ust=110, alt=2215):
    return Image.open(os.path.join(HAM, ad)).convert('RGB').crop((0, ust, 1080, alt))


def eski_cerceve(ad):
    """Eski mağaza görüntülerinin (play/kaynak) telefon çerçevesi içindeki oyun ekranı."""
    return Image.open(os.path.join(KOK, 'play', 'kaynak', ad)).convert('RGB').crop((147, 306, 933, 1920))


def ana_temiz():
    """Ana ekran: oyuncu adı geçen lig duyurusu bandını çıkar, alttaki içeriği yukarı kaydır."""
    im = telefon_ham('ana.jpg', 110, 2215)
    ust, alt = 585 - 110, 812 - 110
    yeni = Image.new('RGB', (im.width, im.height - (alt - ust)))
    yeni.paste(im.crop((0, 0, im.width, ust)), (0, 0))
    yeni.paste(im.crop((0, alt, im.width, im.height)), (0, ust))
    return yeni


# ---- Memleket Savaşı: gerçek harita kesiti + uygulamadaki sıralama penceresi tasarımı ----
LONLAT = {'Bilecik': (29.98, 40.14), 'Van': (43.38, 38.50), 'Kırklareli': (27.22, 41.73), 'Rize': (40.52, 41.02), 'Trabzon': (39.72, 41.00)}
SIRA = [('Bilecik', 12100), ('Van', 12000), ('Kırklareli', 401), ('Rize', 243), ('Trabzon', 70)]


def harita_px(lon, lat):  # harita.jpg içindeki Türkiye haritası (x 60→1030, y 310→720) doğrusal yaklaşık
    return 60 + (lon - 26.0) / (44.8 - 26.0) * 970, 310 + (42.1 - lat) / (42.1 - 36.0) * 410


KIYI = [(600, 361), (640, 367), (660, 374), (700, 379), (740, 381), (790, 378), (840, 361), (860, 348)]


def rotasiz_harita():
    """Oyuncunun rota çizgisini, noktalarını ve 'Çorum' etiketini haritadan sil; Karadeniz kıyısını yeniden çiz."""
    im = Image.open(os.path.join(HAM, 'harita.jpg')).convert('RGB')
    a = np.array(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    yesil = (g > r + 30) & (g > b + 10)
    turuncu = (r > 170) & (r - g > 60) & (b < 130)
    sari = (r > 200) & (g > 140) & (b < 150) & (r - b > 90)
    m = yesil | turuncu | sari
    bolge = np.zeros_like(m); bolge[335:470, 470:905] = True
    beyaz = (a.min(-1) > 236) & bolge                       # noktaların beyaz halkaları, sarı halenin açığı
    m = (m & bolge) | beyaz
    m[425:470, 470:575] |= a[425:470, 470:575].sum(-1) < 560   # 'Çorum' yazısı
    m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & bolge
    xs = np.arange(a.shape[1]); kx, ky = zip(*KIYI)
    kiyi_y = np.interp(xs, kx, ky)
    su = np.array(im.getpixel((720, 345))); kara = np.array(im.getpixel((700, 420))); kenar = np.array(im.getpixel((640, 367)))
    yy = np.arange(a.shape[0])[:, None]
    ustte = yy < kiyi_y[None, :] - 2
    out = a.copy()
    # kara: maskesiz komşuların yumuşak ortalaması (normalize bulanıklık) → haritanın renk geçişi korunur
    tut = (~m & ~ustte & (a.min(-1) > 150) & (a.max(-1) < 245)).astype(np.float32)
    pay = cv2.GaussianBlur(a.astype(np.float32) * tut[..., None], (0, 0), 14)
    payda = cv2.GaussianBlur(tut, (0, 0), 14)[..., None] + 1e-6
    yerel = pay / payda
    out[m & ustte] = su
    out[m & ~ustte] = yerel[m & ~ustte]
    res = Image.fromarray(out.astype(np.uint8))
    ImageDraw.Draw(res).line([(x, y) for x, y in KIYI], fill=tuple(int(v) for v in kenar), width=5, joint='curve')
    return res


def memleket():
    im = arka()
    baslik(im, 'Memleketin için oyna', 'Senin ilin kaçıncı?')
    d = ImageDraw.Draw(im)
    alt = 'Bulduğun her kelime iline puan yazar'
    d.text((W / 2, 280), alt, font=f(36), fill=(220, 230, 245), anchor='ma')
    # harita kartı
    hr = rotasiz_harita().crop((40, 290, 1040, 740)).convert('RGBA')
    hd = ImageDraw.Draw(hr)
    renk = [(255, 196, 0), (205, 214, 228), (214, 136, 60)]
    yon = {'Bilecik': (0, 1), 'Van': (-1, 0), 'Kırklareli': (1, 0)}   # etiket yönü
    for i, (il, puan) in enumerate(SIRA[:3]):
        x, y = harita_px(*LONLAT[il]); x -= 40; y -= 290
        hd.ellipse([x - 30, y - 30, x + 30, y + 30], fill=renk[i] + (110,))
        hd.ellipse([x - 19, y - 19, x + 19, y + 19], fill=renk[i] + (255,), outline=(255, 255, 255, 255), width=4)
        hd.text((x, y + 1), str(i + 1), font=f(22), fill=DEEP, anchor='mm')
        et = f'{il} {puan:,}'.replace(',', '.')
        tw = hd.textlength(et, font=f(28)); dx, dy = yon[il]
        ex = x + 34 if dx > 0 else (x - 34 - tw - 30 if dx < 0 else x - (tw + 30) / 2)
        ey = y + 34 if dy > 0 else y - 23
        hd.rounded_rectangle([ex, ey, ex + tw + 30, ey + 46], radius=23, fill=(10, 31, 68, 235))
        hd.text((ex + 15, ey + 23), et, font=f(28), fill=renk[i] + (255,), anchor='lm')
    kart = Image.new('RGBA', (1000, 450 + 0), (0, 0, 0, 0)); kart.alpha_composite(yuvarla(hr.convert('RGB'), 44))
    base = im.convert('RGBA')
    golge = Image.new('RGBA', (1100, 560), (0, 0, 0, 0)); ImageDraw.Draw(golge).rounded_rectangle([50, 60, 1050, 510], radius=44, fill=(0, 0, 0, 130))
    base.alpha_composite(golge.filter(ImageFilter.GaussianBlur(28)), (-10, 310))
    base.alpha_composite(kart, (40, 350))
    im = base.convert('RGB'); d = ImageDraw.Draw(im)
    # sıralama penceresi (uygulamadaki krem pencere)
    x0, y0, x1, y1 = 70, 850, 1010, 1780
    gol = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gol).rounded_rectangle([x0, y0 + 20, x1, y1 + 20], radius=50, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im.convert('RGBA'), gol.filter(ImageFilter.GaussianBlur(30))).convert('RGB'); d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x1, y1], radius=50, fill=CREAM)
    im.paste(e := emoji('⚔️', 58), (int(W / 2 - 300), y0 + 44), e)
    d.text((W / 2 + 34, y0 + 72), 'Memleket Savaşı', font=f(54), fill=TILEINK, anchor='mm')
    d.text((W / 2, y0 + 140), 'Bu haftanın sıralaması', font=f(30), fill=(120, 108, 80), anchor='mm')
    madalya = ['🥇', '🥈', '🥉']
    for i, (il, puan) in enumerate(SIRA):
        yy = y0 + 200 + i * 104
        d.rounded_rectangle([x0 + 40, yy, x1 - 40, yy + 86], radius=26, fill=(255, 250, 238) if i else (255, 236, 179), outline=(232, 222, 196), width=2)
        if i < 3: im.paste(e := emoji(madalya[i], 52), (x0 + 66, yy + 17), e)
        else: d.text((x0 + 92, yy + 43), f'{i + 1}.', font=f(36), fill=(120, 108, 80), anchor='mm')
        d.text((x0 + 150, yy + 43), il, font=f(40), fill=TILEINK, anchor='lm')
        d.text((x1 - 70, yy + 43), f'{puan:,}'.replace(',', '.'), font=f(40), fill=(150, 104, 12), anchor='rm')
    yy = y0 + 200 + 5 * 104 + 22
    d.rounded_rectangle([x0 + 40, yy, x1 - 40, yy + 96], radius=48, fill=GOLD)
    d.rounded_rectangle([x0 + 40, yy + 84, x1 - 40, yy + 104], radius=10, fill=(168, 119, 14))
    d.rounded_rectangle([x0 + 40, yy, x1 - 40, yy + 92], radius=46, fill=GOLD)
    im.paste(e := emoji('📣', 46), (x0 + 120, yy + 23), e)
    d.text((W / 2 + 30, yy + 47), 'MEMLEKETİME DESTEK ÇAĞIR', font=f(36), fill=DEEP, anchor='mm')
    rozet(im, 'İlk 3 ile haftalık altın ödül', W / 2, 1810, renk=TQ, yazi=(255, 255, 255), boy=32, emj='👑')
    return im


def kaydet(im, no):
    im.convert('RGB').save(os.path.join(CIKTI, f'ekran{no}.png'), optimize=False)


def main():
    s = []
    # Sıra (24.12, kullanıcı onayı: konumlandırma "Memleketin için oyna"): Memleket Savaşı → günlük oyunlar →
    # tur → yeni modlar → kartlar → oynanış → Günün Kelimesi
    s.append(memleket())
    im = arka(); baslik(im, "Harfingo'da her gün", 'yepyeni oyunlar')
    im = telefon(im, ana_temiz(), ust=330)
    rozet(im, 'Akşam Yarışı her gün 21:00', W / 2, 1790, emj='🏁')
    s.append(im)
    im = arka(); baslik(im, 'Kelime kelime', '81 ili gez')
    s.append(telefon(im, telefon_ham('harita.jpg'), ust=330))
    im = arka(); baslik(im, 'Türkiye ne diyor?', 'Tahmin et, bil!')
    s.append(telefon(im, telefon_ham('tnd.jpg', 110, 1900), ust=330))
    im = arka(); baslik(im, 'Haftanın Şifresi', 'harf harf çöz')
    s.append(telefon(im, telefon_ham('sifre.jpg'), ust=330))
    im = arka(); baslik(im, 'Her ilden bir kart', 'albümünü tamamla')
    s.append(telefon(im, telefon_ham('kartlar.jpg'), ust=330))
    im = arka(); baslik(im, 'Parmağını kaydır,', 'kelimeyi yakala')
    s.append(telefon(im, eski_cerceve('oyun-ekrani.png'), ust=330))
    im = arka(); baslik(im, 'Her sabah', 'yeni bir kelime')
    s.append(telefon(im, eski_cerceve('gunun-kelimesi.png'), ust=330))
    for i, im in enumerate(s, 1):
        assert im.size == (W, H)
        kaydet(im, i)
    print(f'{len(s)} görüntü yazıldı: {CIKTI}')


if __name__ == '__main__':
    main()
