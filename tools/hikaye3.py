"""Harfo ve Kayıp Alfabe — sezon 1 bölüm Reels'i (1080x1920, 30 fps). hikaye2'nin yerine geçer.

Yenilikler: kollu-bacaklı, yüzlü Harfo karakteri; kötü karakter Bay Karmaşa (silindir şapkalı karga);
yol sahnesi ve şehir giriş tabelası; tuzak harfli çark; SAĞ/SOL seyirci seçimi ve yorum çağrısı.

bolum.json:
 {"no": 1, "baslik": "HARFO VE KAYIP ALFABE", "plaka": 5, "il_ad": "AMASYA",
  "kelime": "ŞEHZADE", "cark": "ZERŞAKDHE", "bilmece": "Tahta hazırlananlara ne denirdi?",
  "sol": "KALE", "sag": "ÇARŞI", "ses": "<klasör: NN.wav + bilgi.json>",
  "sahneler": ["acilis", "karga", "yol", "tabela", "sehir", "teyze", ..., "cark", "kacis", "secim", "cagri"]}
Çalıştır: CITIES=.. LOGO=.. python3 tools/hikaye3.py bolum.json cikti.mp4 [--kare 1,5,9]
"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
from common import *
from v2 import base, FLAME
import hikaye2 as h2
from hikaye2 import katman, yapistir, karo, sehir_tam, teyze, balon, altyazi, zarf_hesapla, KIRMIZI

LACI = (22, 38, 74)
ALTIN = (242, 182, 50)
ALTIN_K = (178, 124, 20)


# ---------------------------------------------------------------- karakterler
def harfo(im, cx, cy, s, konusma=0.0, t=0.0, kos=0.0, bak=0.0, sasir=0.0, el=0.0):
    """Harfo: oyundaki altın H karosu; gözleri, ağzı, kolları ve bacakları var.
    kos: 0 durur, 1 koşar (bacak/kol salınımı). bak: -1 sola, 1 sağa bakar. sasir: 0..1 şaşkınlık. el: 0..1 sağ kolu kaldırır."""
    d = ImageDraw.Draw(im, 'RGBA')
    hz = 5 + 9 * kos
    zip_ = -abs(math.sin(t * hz)) * s * (0.05 + 0.1 * kos) + math.sin(t * 2.4) * s * 0.015 * (1 - kos)
    yy = cy + zip_
    lw = max(4, int(s * 0.07))
    # gölge
    d.ellipse([cx - s * 0.42, cy + s * 0.86, cx + s * 0.42, cy + s * 0.96], fill=(0, 0, 0, 80))
    # bacaklar
    for i, sx in enumerate((-0.2, 0.2)):
        faz = math.sin(t * hz + i * math.pi) * kos
        kx, ky = cx + sx * s, yy + s * 0.45
        ax = kx + faz * s * 0.22; ay = cy + s * 0.86 - max(0, -faz) * s * 0.12
        d.line([(kx, ky), (ax, ay)], fill=LACI + (255,), width=lw)
        d.ellipse([ax - s * 0.13, ay - s * 0.06, ax + s * 0.13 + s * 0.04, ay + s * 0.05], fill=(255, 255, 255, 255), outline=LACI + (255,), width=3)
        d.line([(ax - s * 0.08, ay + s * 0.01), (ax + s * 0.12, ay + s * 0.01)], fill=KIRMIZI + (255,), width=max(3, lw // 2))
    # kollar
    for i, sx in enumerate((-1, 1)):
        faz = math.sin(t * hz + i * math.pi + math.pi) * kos
        omuz = (cx + sx * s * 0.47, yy + s * 0.05)
        if sx == 1 and el > 0:
            el_ = (omuz[0] + s * 0.3, omuz[1] - s * (0.1 + 0.45 * el) + math.sin(t * 9) * s * 0.03 * el)
        elif sasir > 0:
            el_ = (omuz[0] + sx * s * 0.28, omuz[1] - s * 0.4 * sasir)
        else:
            el_ = (omuz[0] + sx * s * 0.2 + faz * s * 0.1, omuz[1] + s * 0.32 - abs(faz) * s * 0.1)
        d.line([omuz, el_], fill=LACI + (255,), width=lw)
        r = s * 0.075
        d.ellipse([el_[0] - r, el_[1] - r, el_[0] + r, el_[1] + r], fill=(255, 255, 255, 255), outline=LACI + (255,), width=3)
    # gövde: altın karo
    a = s * 0.5; eg = math.sin(t * 2.0) * 0.04 + kos * 0.08
    def don(px, py):
        return (cx + px * math.cos(eg) - py * math.sin(eg), yy + px * math.sin(eg) + py * math.cos(eg))
    def kare_poli(off):
        pts = []
        for k in range(4):
            mx, my = [(1, 1), (-1, 1), (-1, -1), (1, -1)][k]
            for j in range(6):
                ang = (k * 90 + j * 18) * math.pi / 180
                pts.append(don(mx * (a - a * 0.28) + math.cos(ang) * a * 0.28, my * (a - a * 0.28) + math.sin(ang) * a * 0.28 + off))
        return pts
    d.polygon(kare_poli(s * 0.07), fill=ALTIN_K + (255,))
    d.polygon(kare_poli(0), fill=ALTIN + (255,))
    # H harfi (göğüste)
    hx, hy = don(0, a * 0.42)
    text_center(d, hx, hy - s * 0.2, 'H', int(s * 0.36), LACI)
    # gözler
    gb = s * (0.085 + 0.03 * sasir)
    kirp = (t % 3.7) < 0.1
    for gx in (-0.2, 0.2):
        ex, ey = don(gx * s, -s * 0.2)
        if kirp:
            d.line([(ex - gb, ey), (ex + gb, ey)], fill=LACI + (255,), width=max(3, lw // 2))
        else:
            d.ellipse([ex - gb, ey - gb * 1.25, ex + gb, ey + gb * 1.25], fill=(255, 255, 255, 255), outline=LACI + (255,), width=3)
            pr = gb * 0.55; px = ex + bak * gb * 0.4
            d.ellipse([px - pr, ey - pr, px + pr, ey + pr], fill=LACI + (255,))
            d.ellipse([px - pr * 0.2, ey - pr * 0.75, px + pr * 0.35, ey - pr * 0.25], fill=(255, 255, 255, 255))
    # ağız: konuşurken açılır, şaşırınca "O"
    mx, my = don(0, s * 0.02)
    if sasir > 0.3 and konusma < 0.1:
        r = s * 0.06 * sasir
        d.ellipse([mx - r, my - r * 1.2, mx + r, my + r * 1.2], fill=(120, 30, 40, 255))
    else:
        ah = s * (0.02 + 0.11 * konusma)
        d.chord([mx - s * 0.11, my - ah, mx + s * 0.11, my + ah + s * 0.03], 0, 180, fill=(120, 30, 40, 255))
    # yanaklar
    for gx in (-0.3, 0.3):
        ex, ey = don(gx * s, -s * 0.06)
        d.ellipse([ex - s * 0.05, ey - s * 0.03, ex + s * 0.05, ey + s * 0.03], fill=(240, 120, 90, 120))


def karga(im, cx, cy, s, konusma=0.0, t=0.0, yon=1, cirp=1.0, harf=''):
    """Bay Karmaşa: silindir şapkalı, mor fularlı kara karga. yon: 1 sağa, -1 sola bakar. cirp: kanat çırpma şiddeti."""
    d = ImageDraw.Draw(im, 'RGBA')
    K = (28, 24, 38, 255); K2 = (58, 50, 80, 255)
    def p(x, y):
        return (cx + x * s * yon, cy + y * s)
    kan = math.sin(t * 11) * cirp
    # arka kanat
    d.polygon([p(-0.1, -0.05), p(-0.55, -0.45 - 0.35 * kan), p(-0.75, -0.1 - 0.3 * kan), p(-0.3, 0.15)], fill=K2)
    # kuyruk
    d.polygon([p(-0.35, 0.1), p(-0.8, 0.25), p(-0.75, 0.38), p(-0.3, 0.25)], fill=K)
    # gövde
    d.ellipse([cx - s * 0.45, cy - s * 0.25, cx + s * 0.45, cy + s * 0.32], fill=K)
    # bacaklar ve pençede harf
    for bx in (-0.05, 0.12):
        d.line([p(bx, 0.28), p(bx + 0.02, 0.48)], fill=(230, 150, 40, 255), width=max(3, int(s * 0.04)))
    if harf:
        karo(d, cx + 0.05 * s * yon, cy + s * 0.62, s * 0.32, harf)
    # baş
    bx, by = p(0.38, -0.3); r = s * 0.24
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=K)
    # gaga (konuşunca açılır)
    ac = 0.03 + 0.12 * konusma
    d.polygon([p(0.55, -0.34), p(0.92, -0.3 + 0.0), p(0.55, -0.24)], fill=(240, 160, 40, 255))
    d.polygon([p(0.55, -0.26), p(0.85, -0.22 + ac), p(0.55, -0.18 + ac * 0.3)], fill=(205, 120, 20, 255))
    # göz (sinsi kaş)
    ex, ey = p(0.43, -0.36); er = s * 0.07
    d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(255, 255, 255, 255))
    d.ellipse([ex - er * 0.45 + yon * er * 0.3, ey - er * 0.45, ex + er * 0.45 + yon * er * 0.3, ey + er * 0.45], fill=(200, 20, 40, 255))
    d.line([p(0.32, -0.5), p(0.55, -0.43)], fill=(0, 0, 0, 255), width=max(3, int(s * 0.04)))
    # fular
    d.polygon([p(0.2, -0.12), p(0.55, -0.12), p(0.45, 0.0), p(0.25, 0.02)], fill=(140, 60, 200, 255))
    d.polygon([p(0.3, -0.02), p(0.2, 0.22), p(0.34, 0.2)], fill=(140, 60, 200, 255))
    # silindir şapka
    sx, sy = p(0.38, -0.52)
    d.rectangle([sx - s * 0.25, sy - s * 0.02, sx + s * 0.25, sy + s * 0.03], fill=(15, 12, 20, 255))
    d.rectangle([sx - s * 0.15, sy - s * 0.32, sx + s * 0.15, sy], fill=(15, 12, 20, 255))
    d.rectangle([sx - s * 0.15, sy - s * 0.09, sx + s * 0.15, sy - s * 0.03], fill=(140, 60, 200, 255))
    # ön kanat
    d.polygon([p(0.05, -0.08), p(-0.3, -0.55 - 0.45 * kan), p(-0.5, -0.2 - 0.35 * kan), p(-0.15, 0.2)], fill=K)


# ---------------------------------------------------------------- zeminler
@functools.lru_cache(None)
def gece_zemini(plaka):
    im = sehir_tam(plaka, 0.72).copy()
    d = ImageDraw.Draw(im, 'RGBA'); r = random.Random(3)
    for _ in range(140):
        x, y = r.randint(0, W), r.randint(0, 900); k = r.choice((2, 2, 3, 4))
        d.ellipse([x - k, y - k, x + k, y + k], fill=(255, 255, 230, r.randint(90, 230)))
    d.ellipse([760, 300, 960, 500], fill=(250, 240, 200, 230))
    d.ellipse([720, 270, 920, 470], fill=(20, 24, 50, 120))
    return im


@functools.lru_cache(None)
def yol_gok():
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / 900
        c = (int(120 + 110 * min(1, t)), int(190 + 40 * min(1, t)), 255) if y < 900 else (110, 170, 80)
        d.line([(0, y), (W, y)], fill=c)
    d.ellipse([140, 230, 300, 390], fill=(255, 236, 140))
    # uzak tepeler
    for k, (renk, taban) in enumerate([((120, 160, 120), 900), ((90, 140, 90), 930)]):
        pts = [(0, H)] + [(x, taban - 110 * abs(math.sin(x / (260 - k * 60) + k)) - 30) for x in range(0, W + 20, 20)] + [(W, H)]
        d.polygon(pts, fill=renk)
    d.rectangle([0, 930, W, H], fill=(110, 170, 80))
    # yol (perspektif)
    d.polygon([(W / 2 - 30, 900), (W / 2 + 30, 900), (W + 200, H), (-200, H)], fill=(80, 84, 92))
    d.line([(W / 2 - 30, 900), (-200, H)], fill=(240, 240, 240), width=10)
    d.line([(W / 2 + 30, 900), (W + 200, H)], fill=(240, 240, 240), width=10)
    return im


def yol_kare(t, hiz):
    """Akan yol: orta çizgiler ve kenar ağaçları; hiz 0..1."""
    im = yol_gok().copy(); d = ImageDraw.Draw(im, 'RGBA')
    ufuk = 900
    def py(z):          # z: 0 (ufuk) .. 1 (ekran altı)
        return ufuk + (H - ufuk) * z ** 2
    kay = (t * 1.2 * hiz) % 1.0
    for i in range(8):
        z0 = (i / 8 + kay / 8); z1 = z0 + 0.04
        if z1 > 1.05:
            continue
        y0, y1 = py(z0), py(min(z1, 1.0)); w0, w1 = 4 + 30 * z0 ** 2, 4 + 30 * z1 ** 2
        d.polygon([(W / 2 - w0, y0), (W / 2 + w0, y0), (W / 2 + w1, y1), (W / 2 - w1, y1)], fill=(250, 220, 90, 255))
    agac = []
    for i in range(6):
        z = ((i / 6) + kay / 6) % 1.0
        for yan in (-1, 1):
            agac.append((z, yan))
    for z, yan in sorted(agac):
        y = py(z); sc = 0.15 + 1.6 * z ** 2
        x = W / 2 + yan * (60 + 760 * z ** 2) * 1.15
        d.rectangle([x - 10 * sc, y - 120 * sc, x + 10 * sc, y], fill=(110, 70, 40, 255))
        d.ellipse([x - 70 * sc, y - 260 * sc, x + 70 * sc, y - 100 * sc], fill=(46, 120, 60, 255))
        d.ellipse([x - 50 * sc, y - 300 * sc, x + 40 * sc, y - 190 * sc], fill=(64, 150, 72, 255))
    if hiz > 0.3:   # hız çizgileri
        r = random.Random(int(t * 12))
        for _ in range(8):
            yy = r.randint(1150, 1650); xx = r.randint(100, 980)
            d.line([(xx, yy), (xx + r.choice((-1, 1)) * 140, yy)], fill=(255, 255, 255, 110), width=6)
    return im


def tabela(d, cx, taban, k, ad, plaka):
    """Şehir giriş tabelası: mavi zemin, beyaz yazı, iki direk. k: 0..1 yükselme."""
    w, h = 640, 330
    y1 = taban - 340; y0 = y1 - h
    off = (1 - back(k)) * 700
    for px in (cx - w * 0.33, cx + w * 0.33):
        d.rectangle([px - 12, y1 + off, px + 12, taban + off], fill=(150, 155, 165, 255))
    d.rounded_rectangle([cx - w / 2 - 10, y0 - 10 + off, cx + w / 2 + 10, y1 + 10 + off], 28, fill=(255, 255, 255, 255))
    d.rounded_rectangle([cx - w / 2, y0 + off, cx + w / 2, y1 + off], 22, fill=(18, 82, 170, 255))
    text_center(d, cx, y0 + 40 + off, ad, 120, (255, 255, 255))
    d.line([(cx - w * 0.4, y0 + 200 + off), (cx + w * 0.4, y0 + 200 + off)], fill=(255, 255, 255, 200), width=4)
    text_center(d, cx, y0 + 222 + off, f'{plaka:02d}  ·  HOŞ GELDİNİZ', 46, (255, 255, 255))


# ---------------------------------------------------------------- sahneler
def s_acilis(u, b, c):
    im = gece_zemini(b['plaka']).copy(); d = ImageDraw.Draw(im, 'RGBA')
    x = W + 250 - u * 520
    karga(im, x, 560 + math.sin(u * 3) * 30, 230, 0, u, yon=-1)
    r = random.Random(7)
    for i, h in enumerate(b['cark'][:7]):
        t0 = 0.4 + i * 0.45
        if u < t0:
            continue
        q = u - t0; x0 = W + 250 - t0 * 520
        karo(d, x0 + r.randint(-20, 20), 680 + q * q * 500, 90, h, int(255 * clamp(1 - (q - 1.6))))
    a = int(255 * clamp((u - 1.0) / 0.5))
    if a:
        text_center(d, W / 2, 1140, 'HARFO', 150, (255, 215, 106, a), stroke=8, stroke_fill=(90, 20, 0, a))
        text_center(d, W / 2, 1310, 've KAYIP ALFABE', 84, (255, 255, 255, a), stroke=6, stroke_fill=(20, 10, 40, a))
    return im


def s_karga(u, b, c):
    im = gece_zemini(b['plaka']).copy()
    L = katman(); d = ImageDraw.Draw(L)
    for i in range(14):    # dönen mor ışınlar
        a0 = u * 0.4 + i * 2 * math.pi / 14
        d.polygon([(W / 2, 900), (W / 2 + math.cos(a0) * 1500, 900 + math.sin(a0) * 1500),
                   (W / 2 + math.cos(a0 + 0.12) * 1500, 900 + math.sin(a0 + 0.12) * 1500)], fill=(140, 60, 200, 60))
    yapistir(im, L)
    d = ImageDraw.Draw(im, 'RGBA')
    for i, h in enumerate(b['cark']):
        a0 = u * 1.3 + i * 2 * math.pi / len(b['cark'])
        karo(d, W / 2 + math.cos(a0) * 400, 980 + math.sin(a0) * 260, 100, h)
    karga(im, W / 2 - 40, 960 + math.sin(u * 4) * 20, 420 * back(clamp(u / 0.4)), c['konusma'], u, yon=1, cirp=0.6)
    return im


def s_yol(u, b, c):
    im = yol_kare(u, 1.0)
    harfo(im, W / 2, 1290, 320, c['konusma'], u, kos=1.0)
    return im


def s_tabela(u, b, c):
    hiz = 1 - clamp(u / 1.2)
    im = yol_kare(5 + u * hiz, hiz); d = ImageDraw.Draw(im, 'RGBA')
    tabela(d, 700, 1280, clamp((u - 0.1) / 0.7), b['il_ad'], b['plaka'])
    harfo(im, 260, 1440, 300, c['konusma'], u, kos=hiz, bak=1, el=clamp((u - 1.0) / 0.3), sasir=0.4 * clamp((u - 0.8) / 0.3))
    return im


def s_sehir(u, b, c):
    z = 1.0 + 0.12 * clamp(u / max(c['sure'], 0.1))
    tam = sehir_tam(b['plaka'], 0.15)
    w, h = int(W / z), int(H / z)
    x = (W - w) // 2; y = int((H - h) * 0.6)
    im = tam.crop((x, y, x + w, y + h)).resize((W, H), Image.BILINEAR)
    # kara gölge: karga şehrin üstünden süzülür
    kx = -300 + u * 330
    L = katman(); d = ImageDraw.Draw(L)
    d.ellipse([kx - 160, 1300, kx + 160, 1360], fill=(0, 0, 0, 70))
    yapistir(im, L)
    karga(im, kx, 520 + math.sin(u * 2) * 40, 200, 0, u, yon=1, cirp=0.8)
    harfo(im, 840, 1250, 240, 0, u, bak=-1, sasir=clamp((u - 1.5) / 0.4))
    return im


def s_teyze(u, b, c):
    im = sehir_tam(b['plaka'], 0.25, 10).copy()
    kh = c['konusma'] if c['kim'] == 'harfo' else 0
    kt = c['konusma'] if c['kim'] == 'teyze' else 0
    harfo(im, 280, 1260, 280, kh, u, bak=1)
    teyze(im, 790, 1000, 420, kt, u)
    karga(im, 900 - (u * 40) % 1300, 420 + math.sin(u * 2) * 30, 110, 0, u, yon=-1, cirp=0.9)
    return im


def s_cark(u, b, c):
    im = base(1920).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    kelime = b['kelime']; n = len(kelime)
    text_center(d, W / 2, 230, b.get('bilmece', ''), 54, (255, 255, 255))
    s = min(112, 940 // n - 12); x0 = W / 2 - (n - 1) * (s + 12) / 2
    for i in range(n):
        k = back(clamp((u - i * 0.06) / 0.3))
        if k > 0.02:
            karo(d, x0 + i * (s + 12), 420, s * k, '')
    text_center(d, W / 2, 500, f'{n} harf', 46, MUTED)
    cx, cy, R = W / 2, 870, 290
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(250, 246, 236, 255), outline=GOLD + (255,), width=14)
    harfler = list(b['cark'])
    for i, h in enumerate(harfler):
        a = u * 0.2 + i * 2 * math.pi / len(harfler) - math.pi / 2
        kk = back(clamp((u - 0.2 - i * 0.07) / 0.3))
        if kk > 0.02:
            karo(d, cx + math.cos(a) * R * 0.7, cy + math.sin(a) * R * 0.7, 108 * kk, h)
    # tuzak uyarısı
    k = back(clamp((u - 2.2) / 0.4))
    if k > 0.05:
        w = 560 * k
        d.rounded_rectangle([W / 2 - w / 2, 1195, W / 2 + w / 2, 1290], 48, fill=(200, 30, 50, 245))
        if k > 0.9:
            text_center(d, W / 2, 1208, '2 TUZAK HARF VAR!', 52, (255, 255, 255))
    harfo(im, cx, cy - 10, 170, 0, u, sasir=0.3)
    karga(im, 960, 1030 + math.sin(u * 3) * 12, 120, 0, u, yon=-1, cirp=0.5)
    return im


def s_kacis(u, b, c):
    im = sehir_tam(b['plaka'], 0.35, 4).copy()
    q = ease(clamp(u / max(1.0, c['sure'])))
    karga(im, 420 + q * 520, 900 - q * 520, 340 - q * 120, c['konusma'], u, yon=1, cirp=1.2, harf='?')
    harfo(im, 330, 1450, 300, 0, u, bak=1, sasir=1.0)
    return im


@functools.lru_cache(None)
def secim_zemini(sol, sag):
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):   # akşam göğü
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(250 - 140 * t), int(150 - 70 * t), int(110 + 30 * t)))
    # sol: tepe üstünde kale
    d.polygon([(0, 1250), (120, 1000), (420, 950), (560, 1250), (560, H), (0, H)], fill=(90, 70, 60))
    for i in range(5):
        x = 90 + i * 85
        d.rectangle([x, 760, x + 70, 990], fill=(150, 110, 80))
        for j in range(2):
            d.rectangle([x + 4 + j * 36, 730, x + 30 + j * 36, 760], fill=(150, 110, 80))
    d.rectangle([60, 860, 500, 1000], fill=(150, 110, 80))
    d.pieslice([240, 900, 320, 1010], 180, 360, fill=(60, 40, 30)); d.rectangle([240, 950, 320, 1000], fill=(60, 40, 30))
    # sağ: çarşı (tenteli dükkânlar)
    d.rectangle([540, 1000, W, H], fill=(200, 170, 130))
    for i in range(3):
        x = 570 + i * 170
        d.rectangle([x, 820, x + 150, 1000], fill=(235, 215, 180))
        for j in range(5):
            d.polygon([(x + j * 30, 820), (x + j * 30 + 30, 820), (x + j * 30 + 30, 880), (x + j * 30, 880)],
                      fill=(214, 54, 48) if (i + j) % 2 else (255, 255, 255))
        d.rectangle([x + 40, 920, x + 110, 1000], fill=(90, 60, 40))
    d.line([(W / 2, 600), (W / 2, H)], fill=(255, 255, 255), width=6)
    return im


def s_secim(u, b, c):
    im = secim_zemini(b['sol'], b['sag']).copy(); d = ImageDraw.Draw(im, 'RGBA')
    for i, (yazi, x, yon) in enumerate((("SOL", 270, -1), ("SAĞ", 810, 1))):
        k = back(clamp((u - 0.3 - i * 0.25) / 0.4))
        if k <= 0.05:
            continue
        w = 380 * k
        d.rounded_rectangle([x - w / 2, 900, x + w / 2, 1030], 40, fill=(20, 30, 60, 235))
        if k > 0.9:
            text_center(d, x - yon * 35, 912, yazi, 76, GOLD2)
            ux = x + yon * 115
            d.polygon([(ux - yon * 25, 943), (ux - yon * 25, 987), (ux + yon * 25, 965)], fill=GOLD2 + (255,))
            d.polygon([(ux - yon * 55, 950), (ux - yon * 55, 980), (ux - yon * 30, 965)], fill=GOLD2 + (255,))
            text_center(d, x, 1045, b['sol'] if yon < 0 else b['sag'], 60, (255, 255, 255), stroke=4, stroke_fill=(0, 0, 0))
    bak = math.sin(u * 2.5)
    harfo(im, W / 2, 1300, 250, 0, u, bak=bak, sasir=0.5)
    karga(im, W / 2 + math.sin(u * 1.7) * 60, 450, 130, 0, u, yon=1 if bak > 0 else -1, cirp=1.0)
    text_center(d, W / 2, 300, 'Sence Harfo hangi yöne gitsin?', 54, (255, 255, 255), stroke=4, stroke_fill=(40, 20, 30))
    return im


def s_cagri(u, b, c):
    im = base(1920).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    k = back(clamp(u / 0.4)); w = 900 * k
    if w > 20:
        d.rounded_rectangle([W / 2 - w / 2, 260, W / 2 + w / 2, 400], 70, fill=FLAME + (255,))
    if k > 0.9:
        text_center(d, W / 2, 292, 'YORUMLARA YAZ', 66, (255, 255, 255))
    a = int(255 * clamp((u - 0.5) / 0.4))
    if a:
        d.rounded_rectangle([110, 480, W - 110, 860], 40, fill=(255, 255, 255, int(a * 0.95)))
        text_center(d, W / 2, 510, 'Örnek yorum:', 44, (110, 120, 140, a))
        text_center(d, W / 2, 590, f"{'?' * len(b['kelime'])}  +  SAĞ", 80, (20, 30, 60, a))
        text_center(d, W / 2, 700, 'ya da', 40, (110, 120, 140, a))
        text_center(d, W / 2, 750, f"{'?' * len(b['kelime'])}  +  SOL", 80, (20, 30, 60, a))
    a2 = int(255 * clamp((u - 1.4) / 0.4))
    if a2:
        text_center(d, W / 2, 950, 'İlk bilen 3 kişinin adı', 56, (255, 255, 255, a2))
        text_center(d, W / 2, 1025, 'bir sonraki bölümde!', 56, (255, 215, 106, a2))
        text_center(d, W / 2, 1160, f"{len(b['kelime'])} harf · 2 tuzak harf", 46, MUTED + (a2,))
    harfo(im, 330, 1390, 220, 0, u, el=1.0)
    karga(im, 790, 1420 + math.sin(u * 3) * 20, 190, 0, u, yon=-1, cirp=0.7)
    return im


CIZ = {'acilis': s_acilis, 'karga': s_karga, 'yol': s_yol, 'tabela': s_tabela, 'sehir': s_sehir, 'teyze': s_teyze,
       'cark': s_cark, 'kacis': s_kacis, 'secim': s_secim, 'cagri': s_cagri}
KONUSAN_YER = {'harfo': {'tabela': (340, 1180), 'teyze': (300, 1080), 'yol': (W / 2, 1080)},
               'teyze': {'teyze': (760, 840)},
               'karmasa': {'karga': (640, 720), 'kacis': (700, 480)}}
BALON_RENK = {'karmasa': (232, 215, 255)}


def ust_bant(im, b):
    L = katman(); d = ImageDraw.Draw(L)
    t = f"HARFO VE KAYIP ALFABE · BÖLÜM {b['no']}"
    w = d.textlength(t, font=font(32)) + 70
    d.rounded_rectangle([(W - w) / 2, 110, (W + w) / 2, 176], 33, fill=KIRMIZI + (240,))
    text_center(d, W / 2, 121, t, 32, (255, 255, 255))
    return yapistir(im, L)


def kare(b, ak, zarf, t):
    for i, a in enumerate(ak):
        if t < a['bas'] + a['sure'] or i == len(ak) - 1:
            u = max(0.0, t - a['bas'])
            j = i
            while j > 0 and ak[j - 1]['sahne'] == a['sahne']:
                j -= 1
            us = max(0.0, t - ak[j]['bas'])
            k = j; sure_s = 0.0
            while k < len(ak) and ak[k]['sahne'] == a['sahne']:
                sure_s += ak[k]['sure']; k += 1
            konusma = float(zarf[min(len(zarf) - 1, int(t * FPS))]) if u < a['ses'] + 0.05 else 0.0
            c = dict(a, konusma=konusma, sure=sure_s)
            im = CIZ[a['sahne']](us, b, c)
            if u < 0.25 and i > 0 and ak[i - 1]['sahne'] != a['sahne']:
                o = ak[i - 1]; k = i - 1
                while k > 0 and ak[k - 1]['sahne'] == o['sahne']:
                    k -= 1
                onceki = CIZ[o['sahne']](o['bas'] + o['sure'] - ak[k]['bas'], b, dict(o, konusma=0.0, sure=o['sure']))
                im = Image.blend(onceki.convert('RGB'), im.convert('RGB'), ease(u / 0.25))
            if a['sahne'] != 'acilis':
                im = ust_bant(im, b)
            yer = KONUSAN_YER.get(a['kim'], {}).get(a['sahne'])
            if yer:
                im = balon(im, yer[0], yer[1], a['metin'], 'sol' if yer[0] < W / 2 else 'sag', u, BALON_RENK.get(a['kim'], (255, 255, 255)))
            elif a['sahne'] != 'acilis' or u > 2.0:
                im = altyazi(im, a['metin'], u, 1640 if a['sahne'] in ('yol', 'acilis', 'sehir', 'secim', 'cagri') else 1380)
            return im.convert('RGB')


def render(b, cikti):
    h2.CIZ = CIZ   # ses_kur sahne adlarına bakar ('cark' pop sesleri)
    ak, toplam = h2.plan(b); zarf = zarf_hesapla(ak, toplam)
    wav = cikti[:-4] + '.wav'; h2.ses_kur(b, ak, toplam, wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-shortest', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', cikti + '.tmp.mp4'], stdin=subprocess.PIPE)
    for f in range(int(toplam * FPS)):
        p.stdin.write(kare(b, ak, zarf, f / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(cikti + '.tmp.mp4', cikti); os.remove(wav)


if __name__ == '__main__':
    b = json.load(open(sys.argv[1], encoding='utf-8'))
    if not os.path.isabs(b['ses']):
        b['ses'] = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), b['ses'])
    if '--kare' in sys.argv:
        ak, toplam = h2.plan(b); zarf = zarf_hesapla(ak, toplam)
        for zz in sys.argv[sys.argv.index('--kare') + 1].split(','):
            kare(b, ak, zarf, float(zz)).save(f'{sys.argv[2]}-{zz}.jpg', quality=85)
        print('süre', round(toplam, 1), [(a['sahne'], round(a['bas'], 1)) for a in ak])
    else:
        render(b, sys.argv[2])
