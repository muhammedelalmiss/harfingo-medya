#!/usr/bin/env python3
"""Play'e çıkış karuseli (6 kare, 1080x1350) -> instagram/yayin/karusel/k1..k6.png
Ekranlar 30 sn tanıtım videosundaki gerçek oyun ekranlarından alınır (oyuncu adı yok)."""
import os, sys, random, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import magaza_gorsel as mg
import yayin_gorsel as yg
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1350
f = mg.f
KOK = mg.KOK
VIDEO = os.path.join(KOK, 'instagram', 'reels', 'harfingo-tanitim-30sn.mp4')
CIKTI = os.path.join(KOK, 'instagram', 'yayin', 'karusel')
os.makedirs(CIKTI, exist_ok=True)
TMP = tempfile.mkdtemp()


def ekran(t):
    p = os.path.join(TMP, f'{t}.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', VIDEO, '-frames:v', '1', p], check=True)
    return Image.open(p).convert('RGB').crop((130, 310, 950, 1900))   # altın çerçeveli telefon ekranı


def zemin(tohum=1, isik=True):
    im = mg.arka().crop((0, 0, W, H)).copy()
    if isik:
        r = random.Random(tohum); d = ImageDraw.Draw(im)
        for _ in range(70):
            x = r.choice([r.randint(0, 140), r.randint(W - 140, W)]); y = r.randint(40, 700)
            s = r.choice([3, 4, 5, 6]); d.ellipse([x - s, y - s, x + s, y + s], fill=r.choice([mg.GOLD, mg.GOLD2, (255, 255, 255)]))
    return im


def telefon(im, scr, x, y, gen, egim=0):
    s = scr.resize((gen, int(scr.height * gen / scr.width)), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', s.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, s.width - 1, s.height + 80], radius=int(gen * 0.07), fill=255)
    s.putalpha(m)
    if egim:
        s = s.rotate(egim, resample=Image.BICUBIC, expand=True)
    g = Image.new('RGBA', (s.width + 160, s.height + 160), (0, 0, 0, 0))
    g.paste((0, 0, 0, 170), (80, 110), s.getchannel('A')); g = g.filter(ImageFilter.GaussianBlur(40))
    base = im.convert('RGBA'); base.alpha_composite(g, (int(x - 80), int(y - 80))); base.alpha_composite(s, (int(x), int(y)))
    return base.convert('RGB')


def baslik(im, ust, alt, y=86, boy=80):
    d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate([(ust, (255, 255, 255)), (alt, mg.GOLD2)]):
        yy = y + i * int(boy * 1.18)
        d.text((W / 2 + 3, yy + 5), t, font=f(boy), fill=(5, 18, 45), anchor='ma')
        d.text((W / 2, yy), t, font=f(boy), fill=c, anchor='ma')


def sayfa(im, n, top=6):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([W - 132, 30, W - 34, 72], radius=21, fill=(10, 31, 68))
    d.text((W - 83, 52), f'{n}/{top}', font=f(24), fill=(220, 230, 245), anchor='mm')


def kare(no, ust, alt, t, rozet=None):
    im = zemin(no)
    baslik(im, ust, alt)
    im = telefon(im, ekran(t), (W - 660) / 2, 330, 660)
    if rozet:
        mg.rozet(im, rozet[0], W / 2, 1220, renk=mg.TQ, yazi=(255, 255, 255), boy=34, emj=rozet[1])
    sayfa(im, no)
    return im


def kapak():
    im = zemin(0)
    d = ImageDraw.Draw(im)
    mg.rozet(im, "GOOGLE PLAY'DE", W / 2, 64, renk=mg.TQ, yazi=(255, 255, 255), boy=36, emj='🎉')
    d.text((W / 2 + 4, 156), 'YAYINDAYIZ!', font=f(132), fill=(5, 18, 45), anchor='ma')
    d.text((W / 2, 150), 'YAYINDAYIZ!', font=f(132), fill=mg.GOLD2, anchor='ma')
    yg.harf_karo(im, 'HARFİNGO', 330, boy=96, bosluk=12)
    im = telefon(im, ekran(1.2), 90, 520, 470, egim=7)
    im = telefon(im, ekran(11), 520, 500, 470, egim=-6)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([W / 2 - 170, 1240, W / 2 + 170, 1306], radius=33, fill=(10, 31, 68))
    d.text((W / 2 - 18, 1273), 'Kaydır', font=f(32), fill=(255, 255, 255), anchor='mm')
    for k in (0, 18):
        x = W / 2 + 62 + k
        d.line([(x, 1261), (x + 12, 1273), (x, 1285)], fill=mg.GOLD2, width=5)
    return im


def son():
    im = zemin(9)
    d = ImageDraw.Draw(im)
    yg.harf_karo(im, 'HARFİNGO', 120, boy=100, bosluk=12)
    baslik(im, 'Memleketin için', 'hemen oyna!', y=300, boy=92)
    satir = [('📲', 'Profildeki linkten indir', 'ya da Google Play\'de "Harfingo" ara'),
             ('🎁', 'Hediye kodu: YAYIN', 'Ayarlar › Kod gir · +100 altın'),
             ('🏁', 'Bu akşam 21:00 yarışında', 'ilini zirveye taşı')]
    y = 560
    for emj, a, b in satir:
        d.rounded_rectangle([110, y, W - 110, y + 150], radius=36, fill=(18, 48, 95), outline=(52, 92, 160), width=2)
        im.paste(e := mg.emoji(emj, 66), (150, y + 42), e)
        d.text((246, y + 52), a, font=f(42), fill=(255, 255, 255), anchor='lm')
        d.text((246, y + 104), b, font=f(30), fill=mg.GOLD2, anchor='lm')
        y += 176
    yg.cta(im, 1120, metin='Ücretsiz · Google Play', alt='')
    sayfa(im, 6)
    return im


if __name__ == '__main__':
    kareler = [kapak(),
               kare(2, 'Senin ilin kaçıncı?', '81 il yarışıyor', 1.2, ('Her kelime memleketine puan yazar', '⚔️')),
               kare(3, 'Harfleri kaydır,', 'kelimeyi bul!', 11, ('Türkiye turu: 81 il, yüzlerce bölüm', '🗺️')),
               kare(4, 'Her akşam 21:00', 'herkes aynı bulmacada', 15, ('Günlük bulmaca · Haftanın şifresi', '🧩')),
               kare(5, '81 il, 81 kart', 'albümünü tamamla', 24.8, ('Her ilin lezzeti, yeri, sırrı', '🃏')),
               son()]
    for i, k in enumerate(kareler, 1):
        p = os.path.join(CIKTI, f'k{i}.png'); k.save(p, optimize=False); print(p)
