"""Akşam Yarışı tanıtım Reels'i (dikey 1080x1920, ~17 sn, telifsiz sentez müzik).

Sahne akışı: 21:00 saati → "Türkiye aynı bulmacada" (harf karoları) → 15 dk / en hızlı kazanır (kronometre)
→ ödüller (ilk 3 + bitiren herkes) → memleketin için (ilk 100) → kapanış çağrısı.
Çalıştır:  LOGO=<logo.png> python3 tools/yaris_reel.py cikti.mp4 [--kare 3.0,9.5,...]
"""
import math, os, subprocess, sys
from PIL import Image, ImageDraw
import ses
from common import *
from v2 import base, _logo, NAVY, FLAME

KIRMIZI = (214, 54, 48)
S = [('saat', 2.6), ('ayni', 3.2), ('hiz', 3.0), ('odul', 3.6), ('memleket', 2.6), ('kapanis', 2.4)]
BAS = {}
_t = 0.0
for ad, sure in S:
    BAS[ad] = _t; _t += sure
SURE = _t
GECIS = 0.35


@functools.lru_cache(None)
def arka():
    return base(1920).convert('RGB')


def katman():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def rozet(d, y, metin, k=1.0, renk=KIRMIZI):
    f = font(44); w = (d.textlength(metin, font=f) + 90) * k
    if w > 20:
        d.rounded_rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 86], 43, fill=renk + (255,))
    if k > 0.9:
        text_center(d, W / 2, y + 14, metin, 44, (255, 255, 255))


def karo(d, cx, cy, s, harf, a=255):
    d.rounded_rectangle([cx - s / 2, cy - s / 2 + 8, cx + s / 2, cy + s / 2 + 8], 22, fill=(150, 110, 40, a))
    d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], 22, fill=TILE + (a,))
    f = font(int(s * 0.62)); w = d.textlength(harf, font=f)
    d.text((cx - w / 2, cy - s * 0.43), harf, font=f, fill=INK + (a,))


def sahne_saat(t):
    im = arka().copy(); L = katman(); d = ImageDraw.Draw(L)
    rozet(d, 250, 'YENİ · HER AKŞAM', back(clamp(t / 0.4)))
    k = back(clamp((t - 0.2) / 0.5))
    r = 260 * k
    if r > 5:
        cx, cy = W / 2, 880
        d.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=GOLD + (255,))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 246, 236, 255))
        for i in range(12):
            a = i * math.pi / 6
            d.line([(cx + math.sin(a) * r * 0.82, cy - math.cos(a) * r * 0.82), (cx + math.sin(a) * r * 0.93, cy - math.cos(a) * r * 0.93)],
                   fill=INK + (255,), width=10 if i % 3 == 0 else 5)
        # akrep 9'da, yelkovan 12'ye doğru döner (21:00)
        yel = -math.pi / 2 + (1 - ease(clamp((t - 0.4) / 1.2))) * -1.4 * math.pi
        d.line([(cx, cy), (cx + math.cos(math.pi) * r * 0.5, cy)], fill=INK + (255,), width=18)
        d.line([(cx, cy), (cx + math.cos(yel) * r * 0.75, cy + math.sin(yel) * r * 0.75)], fill=KIRMIZI + (255,), width=12)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=INK + (255,))
    a = int(255 * clamp((t - 0.9) / 0.4))
    text_center(d, W / 2, 1200, '21:00', 190, GOLD2 + (a,), stroke=8, stroke_fill=(120, 80, 0, a))
    text_center(d, W / 2, 1440, 'Akşam Yarışı başlıyor', 66, (255, 255, 255, a))
    im.paste(L, (0, 0), L)
    return im


def sahne_ayni(t):
    im = arka().copy(); L = katman(); d = ImageDraw.Draw(L)
    caption(im, [('Türkiye', (255, 255, 255), 96), ('AYNI bulmacada!', GOLD2, 104)], t, y0=230)
    harf = 'YARIŞ'
    s = 170; x0 = W / 2 - (len(harf) - 1) * (s + 24) / 2
    for i, h in enumerate(harf):
        k = back(clamp((t - 0.45 - i * 0.12) / 0.35))
        if k > 0.02:
            karo(d, x0 + i * (s + 24), 900, s * k, h)
    # herkes aynı anda: şehir noktaları
    sehir = ['İstanbul', 'Ankara', 'İzmir', 'Van', 'Trabzon', 'Antalya']
    for i, ad in enumerate(sehir):
        k = ease(clamp((t - 1.3 - i * 0.1) / 0.3))
        if k <= 0:
            continue
        a = int(255 * k); col, row = i % 3, i // 3
        x = 150 + col * 300; y = 1170 + row * 120
        d.rounded_rectangle([x, y, x + 260, y + 86], 43, fill=(36, 70, 128, a))
        d.ellipse([x + 22, y + 28, x + 52, y + 58], fill=(80, 220, 120, a))
        d.text((x + 66, y + 16), ad, font=font(40), fill=(255, 255, 255, a))
    a = int(255 * clamp((t - 2.0) / 0.4))
    text_center(d, W / 2, 1490, 'Aynı anda, aynı harfler', 54, MUTED + (a,), bold=False)
    im.paste(L, (0, 0), L)
    return im


def sahne_hiz(t):
    im = arka().copy(); L = katman(); d = ImageDraw.Draw(L)
    caption(im, [('15 dakika', (255, 255, 255), 104), ('En hızlı kazanır!', GOLD2, 96)], t, y0=230)
    k = back(clamp((t - 0.3) / 0.4))
    if k > 0.02:
        w, h = 640 * k, 300 * k
        d.rounded_rectangle([W / 2 - w / 2, 860 - h / 2, W / 2 + w / 2, 860 + h / 2], 60, fill=(250, 246, 236, 255))
        if k > 0.9:
            sn = min(48, int(max(0, t - 0.5) * 22))
            text_center(d, W / 2, 760, f'00:{sn:02d}', 150, KIRMIZI + (255,))
    a = int(255 * clamp((t - 1.1) / 0.4))
    text_center(d, W / 2, 1120, 'Her ipucu +15 saniye', 56, (255, 255, 255, a))
    text_center(d, W / 2, 1210, 'Süreyi sunucu tutar, hile yok', 46, MUTED + (a,), bold=False)
    im.paste(L, (0, 0), L)
    return im


def sahne_odul(t):
    im = arka().copy(); L = katman(); d = ImageDraw.Draw(L)
    caption(im, [('Ödüller', GOLD2, 110)], t, y0=230)
    satir = [('1.', '100 altın', (242, 182, 50)), ('2.', '60 altın', (200, 208, 222)), ('3.', '40 altın', (205, 127, 50))]
    for i, (no, odul, renk) in enumerate(satir):
        k = ease(clamp((t - 0.35 - i * 0.22) / 0.35))
        if k <= 0:
            continue
        a = int(255 * k); y = 520 + i * 190; off = (1 - k) * 120
        d.rounded_rectangle([110 + off, y, W - 110 + off, y + 160], 50, fill=(36, 70, 128, a))
        d.ellipse([150 + off, y + 25, 260 + off, y + 135], fill=renk + (a,))
        text_center(d, 205 + off, y + 38, no, 56, INK + (a,))
        d.text((300 + off, y + 38), odul, font=font(68), fill=(255, 255, 255, a))
        coin(d, W - 200 + off, y + 80, 44)
    k = back(clamp((t - 1.5) / 0.45))
    if k > 0.02:
        w = 860 * k
        d.rounded_rectangle([W / 2 - w / 2, 1150, W / 2 + w / 2, 1390], 60, fill=FLAME + (255,))
        if k > 0.9:
            text_center(d, W / 2, 1178, 'Bitiren HERKESE', 64, (255, 255, 255))
            text_center(d, W / 2, 1270, '+15 altın hediye', 70, (255, 255, 255))
    im.paste(L, (0, 0), L)
    return im


def sahne_memleket(t):
    im = arka().copy(); L = katman(); d = ImageDraw.Draw(L)
    caption(im, [('Memleketin için', (255, 255, 255), 96), ('yarış!', GOLD2, 120)], t, y0=280)
    k = back(clamp((t - 0.4) / 0.45))
    if k > 0.02:
        r = 210 * k
        d.ellipse([W / 2 - r, 900 - r, W / 2 + r, 900 + r], fill=GOLD + (255,))
        if k > 0.9:
            text_center(d, W / 2, 815, 'İLK', 60, INK + (255,))
            text_center(d, W / 2, 860, '100', 120, INK + (255,))
    a = int(255 * clamp((t - 1.0) / 0.4))
    text_center(d, W / 2, 1180, 'iline bonus puan kazandırır', 58, (255, 255, 255, a))
    text_center(d, W / 2, 1270, 'Hangi il birinci olacak?', 50, MUTED + (a,), bold=False)
    im.paste(L, (0, 0), L)
    return im


def sahne_kapanis(t):
    im = arka().copy(); L = katman(); d = ImageDraw.Draw(L)
    k = back(clamp(t / 0.5)); s = int(260 * k)
    if s > 4:
        lg = _logo().resize((s, s)); L.paste(lg, (W // 2 - s // 2, 470 + (260 - s) // 2), lg)
    text_center(d, W / 2, 770, 'Harfingo', 120, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
    rozet(d, 950, 'Her akşam 21:00 · Akşam Yarışı', ease(clamp((t - 0.3) / 0.4)))
    a = int(255 * clamp((t - 0.6) / 0.4))
    text_center(d, W / 2, 1110, 'Ana sayfadaki kırmızı karttan katıl', 50, (255, 255, 255, a), bold=False)
    text_center(d, W / 2, 1300, '@harfingo', 54, MUTED + (a,))
    im.paste(L, (0, 0), L)
    return im


CIZ = {'saat': sahne_saat, 'ayni': sahne_ayni, 'hiz': sahne_hiz, 'odul': sahne_odul, 'memleket': sahne_memleket, 'kapanis': sahne_kapanis}


def kare(t):
    sira = [a for a, _ in S]
    for i, (ad, sure) in enumerate(S):
        u = t - BAS[ad]
        if 0 <= u < sure or i == len(S) - 1:
            im = CIZ[ad](u)
            if u > sure - GECIS and i + 1 < len(S):   # sonraki sahne aşağıdan kayar
                q = ease((u - (sure - GECIS)) / GECIS)
                sonraki = CIZ[sira[i + 1]](0)
                y = int(H * (1 - q)); im.paste(sonraki.crop((0, 0, W, H - y)), (0, y))
            return im


def render(path):
    olay = [(0.1, 'pop'), (0.5, 'tik'), (1.0, 'tik'), (1.5, 'tik'), (1.9, 'zil')]
    olay += [(BAS['ayni'] + 0.45 + i * 0.12, 'pop') for i in range(5)] + [(BAS['ayni'] - 0.2, 'whoosh')]
    olay += [(BAS['hiz'] - 0.2, 'whoosh')] + [(BAS['hiz'] + 0.6 + i * 0.4, 'tik2') for i in range(5)]
    olay += [(BAS['odul'] - 0.2, 'whoosh')] + [(BAS['odul'] + 0.4 + i * 0.22, 'pop') for i in range(3)] + [(BAS['odul'] + 1.6, 'zil')]
    olay += [(BAS['memleket'] - 0.2, 'whoosh'), (BAS['memleket'] + 0.5, 'pop'), (BAS['kapanis'], 'final')]
    ses.muzik(path[:-4] + '.wav', SURE, tohum='aksam-yarisi', olaylar=olay, muzik_seviye=0.5)
    n = int(SURE * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', path[:-4] + '.wav', '-shortest', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', path + '.tmp.mp4'], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(kare(f / FPS).convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(path + '.tmp.mp4', path)
    os.remove(path[:-4] + '.wav')
    return path


if __name__ == '__main__':
    if '--kare' in sys.argv:
        out = sys.argv[1]
        for z in sys.argv[sys.argv.index('--kare') + 1].split(','):
            kare(float(z)).convert('RGB').save(f'{out}-{z}.jpg', quality=85)
    else:
        render(sys.argv[1])
