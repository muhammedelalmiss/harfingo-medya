"""Harfo'nun Maceraları — animasyonlu, çok sesli hikâye Reels'i (1080x1920, 30 fps).

bolum.json:
 {"no": 1, "baslik": "KAYIP MÜHÜR", "plaka": 5, "nereden": 34, "sonraki": 53,
  "kelime": "ŞEHZADE", "karisik": "ZEAŞDEH",
  "ses": "<klasör: NN.wav + bilgi.json (kim, metin, sure)>",
  "sahneler": ["acilis","harita","sehir","teyze","teyze","teyze","dag","cark","cark","cagri"],
  "karakter": {"ad": "Nermin Teyze", "tur": "teyze"},
  "kutu_alt": [x0,y0,x1,y1], "kutu_ust": [x0,y0,x1,y1]}
Her seslendirme satırı bir sahneye denk gelir. Konuşan karakterin ağzı sesin şiddetine göre oynar;
karakter sözleri konuşma balonunda, anlatıcı sözleri altyazıda görünür. Ses: anlatım + alçak müzik (ducking) + efekt.
Çalıştır: CITIES=.. LOGO=.. python3 tools/hikaye2.py bolum.json cikti.mp4 [--kare 1,5,9]
"""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import ses
from common import *
from v2 import base, _logo, NAVY, FLAME

BOSLUK = 0.1
SON = 1.4
GEO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turkiye.json')))
KIRMIZI = (214, 54, 48)
TEN = (241, 196, 160)


# ---------------------------------------------------------------- yardımcılar
def katman():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def yapistir(im, L):
    im.paste(L, (0, 0), L)
    return im


def sar(metin, size, genislik):
    f = font(size); d = ImageDraw.Draw(Image.new('L', (1, 1))); sat, cur = [], ''
    for k in metin.split():
        t = (cur + ' ' + k).strip()
        if d.textlength(t, font=f) <= genislik:
            cur = t
        else:
            sat.append(cur); cur = k
    if cur:
        sat.append(cur)
    return sat


def karo(d, cx, cy, s, h, a=255):
    d.rounded_rectangle([cx - s / 2, cy - s / 2 + 7, cx + s / 2, cy + s / 2 + 7], 20, fill=(150, 110, 40, a))
    d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], 20, fill=TILE + (a,))
    if h:
        f = font(int(s * 0.6)); w = d.textlength(h, font=f)
        d.text((cx - w / 2, cy - s * 0.43), h, font=f, fill=INK + (a,))


@functools.lru_cache(None)
def sehir(plaka):
    return Image.open(os.path.join(CITIES, f'{plaka}.webp')).convert('RGB')


@functools.lru_cache(None)
def sehir_tam(plaka, karart=0.0, bulanik=0):
    """Şehir çizimi ekranı kaplayacak şekilde (orta kırpım), isteğe bağlı karartma/bulanıklık."""
    s = sehir(plaka); oran = max(W / s.width, H / s.height) * 1.02
    im = s.resize((int(s.width * oran), int(s.height * oran)), Image.LANCZOS)
    x = (im.width - W) // 2; y = (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H))
    if bulanik:
        im = im.filter(ImageFilter.GaussianBlur(bulanik))
    if karart:
        im = Image.blend(im, Image.new('RGB', (W, H), (10, 14, 40)), karart)
    return im


def yakin(plaka, kutu, z):
    s = sehir(plaka); sw, sh = s.size
    x0, y0, x1, y1 = kutu
    cx, cy = (x0 + x1) / 2 * sw, (y0 + y1) / 2 * sh
    bw, bh = (x1 - x0) * sw / z, (y1 - y0) * sh / z
    oran = W / bw; bh = min(bh, H / oran)
    p = s.crop((int(cx - bw / 2), int(cy - bh / 2), int(cx + bw / 2), int(cy + bh / 2)))
    return p.resize((W, int(p.height * W / p.width)), Image.LANCZOS)


# ---------------------------------------------------------------- karakterler
def harfo(im, cx, cy, s, konusma=0.0, t=0.0):
    """Harfo: logo; konuşurken nabız gibi büyür, hep hafifçe zıplar."""
    zip_ = math.sin(t * 6) * 8
    k = 1 + 0.07 * konusma
    lg = _logo().resize((int(s * k), int(s * k)))
    aci = math.sin(t * 3.1) * 4
    lg = lg.rotate(aci, resample=Image.BICUBIC)
    # gölge
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([cx - s * 0.38, cy + s * 0.52, cx + s * 0.38, cy + s * 0.62], fill=(0, 0, 0, 70))
    im.paste(lg, (int(cx - lg.width / 2), int(cy - lg.height / 2 + zip_)), lg)


def teyze(im, cx, cy, s, konusma=0.0, t=0.0):
    """Basit vektör teyze: yazmalı baş, göz kırpma, sese göre açılan ağız."""
    d = ImageDraw.Draw(im, 'RGBA')
    sal = math.sin(t * 2.2) * 4
    # gövde (entari)
    d.rounded_rectangle([cx - s * 0.42, cy + s * 0.28, cx + s * 0.42, cy + s * 1.15], int(s * 0.25), fill=(120, 60, 140))
    for i in range(6):   # entari çiçekleri
        x = cx - s * 0.3 + (i % 3) * s * 0.3; y = cy + s * 0.5 + (i // 3) * s * 0.3
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(250, 210, 90))
    # yazma (yüzü saran başörtüsü) + yüz
    hx, hy, r = cx + sal, cy, s * 0.3
    YAZMA = (222, 60, 70)
    d.ellipse([hx - r * 1.3, hy - r * 1.35, hx + r * 1.3, hy + r * 1.3], fill=YAZMA)
    d.polygon([(hx - r * 1.2, hy + r * 0.4), (hx + r * 1.2, hy + r * 0.4), (hx + r * 0.9, hy + r * 1.75), (hx - r * 0.9, hy + r * 1.75)], fill=YAZMA)
    for i in range(16):   # yüz çevresindeki oya
        a = i * 2 * math.pi / 16
        ox, oy = hx + math.cos(a) * r * 1.02, hy + 0.05 * r + math.sin(a) * r * 1.08
        d.ellipse([ox - 8, oy - 8, ox + 8, oy + 8], fill=(255, 236, 150))
    d.ellipse([hx - r * 0.88, hy - r * 0.85, hx + r * 0.88, hy + r * 0.98], fill=TEN)
    # gözler (3 sn'de bir kırpar)
    kirp = (t % 3.2) < 0.12
    for gx in (-0.38, 0.38):
        ex, ey = hx + gx * r, hy + r * 0.05
        if kirp:
            d.line([(ex - 14, ey), (ex + 14, ey)], fill=(40, 30, 30), width=5)
        else:
            d.ellipse([ex - 11, ey - 13, ex + 11, ey + 13], fill=(40, 30, 30))
            d.ellipse([ex - 4, ey - 9, ex + 3, ey - 2], fill=(255, 255, 255))
    d.ellipse([hx - r * 0.72, hy + r * 0.3, hx - r * 0.42, hy + r * 0.5], fill=(240, 140, 140, 150))
    d.ellipse([hx + r * 0.42, hy + r * 0.3, hx + r * 0.72, hy + r * 0.5], fill=(240, 140, 140, 150))
    # ağız
    ah = 6 + 30 * konusma
    d.ellipse([hx - r * 0.22, hy + r * 0.48 - ah / 2, hx + r * 0.22, hy + r * 0.48 + ah / 2], fill=(150, 40, 50))


def balon(im, x, y, metin, yon='sol', u=1.0, renk=(255, 255, 255)):
    """Konuşma balonu: (x, y) balonun kuyruk ucu. yon: kuyruk hangi alttan çıkıyor."""
    L = katman(); d = ImageDraw.Draw(L)
    size = 50; sat = sar(metin, size, 760)
    while len(sat) > 4 and size > 38:
        size -= 3; sat = sar(metin, size, 760)
    gen = max(d.textlength(s, font=font(size)) for s in sat) + 70
    yuk = len(sat) * size * 1.22 + 46
    k = back(clamp(u / 0.25))
    bx0 = max(40, min(W - 40 - gen, x - (gen * 0.25 if yon == 'sol' else gen * 0.75)))
    by1 = y - 40; by0 = by1 - yuk
    cx, cy = bx0 + gen / 2, by1
    def olc(px, py):
        return (cx + (px - cx) * k, cy + (py - cy) * k)
    if k > 0.02:
        d.rounded_rectangle([*olc(bx0, by0), *olc(bx0 + gen, by1)], 40, fill=renk + (250,), outline=(20, 30, 60, 255), width=5)
        kx = min(max(x, bx0 + 60), bx0 + gen - 60)
        d.polygon([olc(kx - 30, by1 - 3), olc(kx + 30, by1 - 3), olc(x, y)], fill=renk + (250,))
        d.line([olc(kx - 30, by1), olc(x, y), olc(kx + 30, by1)], fill=(20, 30, 60, 255), width=5)
        if k > 0.9:
            for i, s in enumerate(sat):
                text_center(d, cx, by0 + 22 + i * size * 1.22, s, size, (20, 30, 60))
    return yapistir(im, L)


def altyazi(im, metin, u, y0=1380):
    L = katman(); d = ImageDraw.Draw(L)
    size = 56; sat = sar(metin, size, 900)
    while len(sat) > 3 and size > 42:
        size -= 3; sat = sar(metin, size, 900)
    k = ease(clamp(u / 0.25)); a = int(255 * k)
    h = len(sat) * size * 1.25 + 46
    d.rounded_rectangle([60, y0 - 23, W - 60, y0 - 23 + h], 34, fill=(5, 10, 30, int(185 * k)))
    for i, s in enumerate(sat):
        text_center(d, W / 2, y0 + i * size * 1.25, s, size, (255, 255, 255, a), stroke=3, stroke_fill=(0, 0, 0, a))
    return yapistir(im, L)


def ust_bant(im, b):
    L = katman(); d = ImageDraw.Draw(L)
    t = f"HARFO'NUN MACERALARI · BÖLÜM {b['no']}"
    w = d.textlength(t, font=font(34)) + 70
    d.rounded_rectangle([(W - w) / 2, 110, (W + w) / 2, 180], 35, fill=KIRMIZI + (240,))
    text_center(d, W / 2, 122, t, 34, (255, 255, 255))
    return yapistir(im, L)


# ---------------------------------------------------------------- sahneler
def s_acilis(u, b, c):
    im = sehir_tam(b['plaka'], 0.55).copy()
    L = katman(); d = ImageDraw.Draw(L)
    # sallanan mühür
    sal = math.sin(u * 18) * 10 * (1 - clamp(u / 1.5))
    k = back(clamp(u / 0.5)); r = 170 * k
    if r > 3:
        cx, cy = W / 2 + sal, 640
        d.ellipse([cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14], fill=(120, 20, 20, 255))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(196, 40, 40, 255))
        if k > 0.9:
            text_center(d, cx, cy - 95, '?', 170, (255, 230, 200))
    a = int(255 * clamp((u - 0.5) / 0.3))
    text_center(d, W / 2, 900, b.get('baslik', 'KAYIP MÜHÜR'), 130, (255, 215, 106, a), stroke=7, stroke_fill=(90, 20, 0, a))
    yapistir(im, L)
    return im


@functools.lru_cache(None)
def harita_zemin():
    im = base(1920).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    x0, y0, gen = 60, 500, W - 120
    yuk = gen / ((45.0 - 25.6) * 0.777 / (42.4 - 35.6))
    def p(lon, lat):
        return (x0 + (lon - 25.6) / (45.0 - 25.6) * gen, y0 + (42.4 - lat) / (42.4 - 35.6) * yuk)
    sinir = [p(*q) for q in GEO['sinir']]
    d.polygon([(x + 8, y + 10) for x, y in sinir], fill=(0, 0, 0, 90))
    d.polygon(sinir, fill=(243, 231, 198), outline=(150, 120, 70))
    for g in ('marmara', 'van'):
        if g in GEO:
            d.polygon([p(*q) for q in GEO[g]], fill=(28, 78, 134))
    for pl, (lon, lat) in GEO['il'].items():
        x, y = p(lon, lat); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(150, 120, 70))
    return im, p


def s_harita(u, b, c):
    zemin, p = harita_zemin()
    im = zemin.copy(); d = ImageDraw.Draw(im, 'RGBA')
    a = p(*GEO['il'][str(b.get('nereden', 34))]); z = p(*GEO['il'][str(b['plaka'])])
    q = ease(clamp((u - 0.2) / max(0.5, c['sure'] - 1.2)))
    # kesikli rota
    n = 40
    for i in range(int(n * q)):
        t0, t1 = i / n, (i + 0.5) / n
        def yay(t):
            return (a[0] + (z[0] - a[0]) * t, a[1] + (z[1] - a[1]) * t - math.sin(t * math.pi) * 120)
        d.line([yay(t0), yay(t1)], fill=KIRMIZI + (255,), width=8)
    hx = a[0] + (z[0] - a[0]) * q; hy = a[1] + (z[1] - a[1]) * q - math.sin(q * math.pi) * 120
    harfo(im, hx, hy - 60, 130, 0, u)
    if q > 0.98:
        k = back(clamp((u - (0.2 + max(0.5, c['sure'] - 1.2))) / 0.35))
        d = ImageDraw.Draw(im, 'RGBA')
        d.ellipse([z[0] - 22 * k, z[1] - 22 * k, z[0] + 22 * k, z[1] + 22 * k], fill=KIRMIZI + (255,))
        ad = b.get('il_ad', '')
        if ad and k > 0.5:
            w = d.textlength(ad, font=font(56)) + 50
            d.rounded_rectangle([z[0] - w / 2, z[1] + 40, z[0] + w / 2, z[1] + 120], 40, fill=(20, 30, 60, 240))
            text_center(d, z[0], z[1] + 50, ad, 56, GOLD2)
    return im


def s_sehir(u, b, c):
    """Şehrin çizimi ekranı kaplar, kamera yavaşça ırmak kıyısına yaklaşır; Harfo soldan yürüyerek gelir."""
    z = 1.0 + 0.12 * clamp(u / max(c['sure'], 0.1))
    tam = sehir_tam(b['plaka'])
    w, h = int(W / z), int(H / z)
    x = (W - w) // 2; y = int((H - h) * 0.8)
    im = tam.crop((x, y, x + w, y + h)).resize((W, H), Image.LANCZOS)
    harfo(im, -200 + min(1.0, u / 1.0) * 470, 1180, 270, c['konusma'], u)
    return im


def s_teyze(u, b, c):
    im = sehir_tam(b['plaka'], 0.25, 10).copy()
    kh = c['konusma'] if c['kim'] == 'harfo' else 0
    kt = c['konusma'] if c['kim'] == 'teyze' else 0
    harfo(im, 280, 1180, 260, kh, u)
    teyze(im, 790, 1000, 420, kt, u)
    return im


def s_dag(u, b, c):
    z = 1.0 + 0.1 * clamp(u / max(c['sure'], 0.1))
    p = yakin(b['plaka'], tuple(b.get('kutu_ust', (0.2, 0.05, 0.8, 0.55))), z)
    im = base(1920).convert('RGB'); im.paste(p, (0, 230))
    d = ImageDraw.Draw(im, 'RGBA')
    harfler = list(b.get('karisik', b['kelime']))
    r = random.Random(5)
    for i, h in enumerate(harfler):
        k = clamp((u - 0.6 - i * 0.18) / 0.5)
        if k <= 0:
            continue
        x = 130 + i * (820 / max(1, len(harfler) - 1)); yh = 1010 + r.randint(-40, 50)
        y = yh - (1 - ease(k)) * 700
        karo(d, x, y, 110, h)
    harfo(im, W / 2, 1215, 190, c['konusma'], u)
    return im


def s_cark(u, b, c):
    im = base(1920).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    kelime = b['kelime']; n = len(kelime)
    text_center(d, W / 2, 250, 'Mührün üstünde yazan kelime?', 62, (255, 255, 255))
    s = min(120, 940 // n - 12); x0 = W / 2 - (n - 1) * (s + 12) / 2
    for i in range(n):
        k = back(clamp((u - i * 0.06) / 0.3))
        if k > 0.02:
            karo(d, x0 + i * (s + 12), 440, s * k, '')
    text_center(d, W / 2, 520, f'{n} harf', 46, MUTED)
    # çark (oyundaki gibi)
    cx, cy, R = W / 2, 930, 300
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(250, 246, 236, 255), outline=GOLD + (255,), width=14)
    harfler = list(b.get('karisik', kelime))
    don = u * 0.25
    for i, h in enumerate(harfler):
        a = don + i * 2 * math.pi / len(harfler) - math.pi / 2
        kk = back(clamp((u - 0.2 - i * 0.07) / 0.3))
        if kk > 0.02:
            karo(d, cx + math.cos(a) * R * 0.66, cy + math.sin(a) * R * 0.66, 120 * kk, h)
    harfo(im, W / 2, cy, 150, c['konusma'], u)
    return im


def s_cagri(u, b, c):
    zemin, p = harita_zemin()
    im = zemin.copy(); d = ImageDraw.Draw(im, 'RGBA')
    k = back(clamp(u / 0.4)); w = 900 * k
    if w > 20:
        d.rounded_rectangle([W / 2 - w / 2, 250, W / 2 + w / 2, 390], 70, fill=FLAME + (255,))
    if k > 0.9:
        text_center(d, W / 2, 282, 'Cevabını yorumlara yaz', 60, (255, 255, 255))
    if b.get('sonraki'):
        z = p(*GEO['il'][str(b['sonraki'])])
        pul = 1 + 0.25 * math.sin(u * 6)
        d.ellipse([z[0] - 34 * pul, z[1] - 34 * pul, z[0] + 34 * pul, z[1] + 34 * pul], fill=KIRMIZI + (200,))
        text_center(d, z[0], z[1] - 40, '?', 64, (255, 255, 255))
        text_center(d, W / 2, 1130, 'Sıradaki durak…', 60, GOLD2)
    return im


CIZ = {'acilis': s_acilis, 'harita': s_harita, 'sehir': s_sehir, 'teyze': s_teyze, 'dag': s_dag, 'cark': s_cark, 'cagri': s_cagri}
KONUSAN_YER = {'harfo': {'sehir': (440, 1020), 'teyze': (300, 1010), 'dag': (W / 2, 1100), 'cark': (W / 2, 1060), },
               'teyze': {'teyze': (760, 840)}}


# ---------------------------------------------------------------- zamanlama ve ses
def plan(b):
    bilgi = json.load(open(os.path.join(b['ses'], 'bilgi.json'), encoding='utf-8'))['satirlar']
    t = 0.25; ak = []
    for i, s in enumerate(bilgi):
        sure = s['sure'] + BOSLUK + (SON if i == len(bilgi) - 1 else 0)
        ak.append({'bas': t, 'sure': sure, 'ses': s['sure'], 'metin': s['metin'], 'kim': s.get('kim', 'anlatici'),
                   'dosya': os.path.join(b['ses'], s['dosya']), 'sahne': b['sahneler'][i]})
        t += sure
    return ak, t


def zarf_hesapla(ak, toplam):
    """Her satırın ses şiddeti (kare başına 0..1): ağız animasyonu için."""
    z = np.zeros(int(toplam * FPS) + 2, dtype=np.float32)
    for a in ak:
        with wave.open(a['dosya']) as w:
            x = np.abs(np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)) / 32768
            fr = w.getframerate()
        adim = fr // FPS
        for i in range(len(x) // adim):
            j = int(a['bas'] * FPS) + i
            if j < len(z):
                z[j] = max(z[j], x[i * adim:(i + 1) * adim].mean())
    return np.clip(z / max(1e-6, np.percentile(z[z > 0], 90) if (z > 0).any() else 1), 0, 1)


def kare(b, ak, zarf, t):
    for i, a in enumerate(ak):
        if t < a['bas'] + a['sure'] or i == len(ak) - 1:
            u = max(0.0, t - a['bas'])
            j = i
            while j > 0 and ak[j - 1]['sahne'] == a['sahne']:
                j -= 1
            us = max(0.0, t - ak[j]['bas'])   # sahnenin başından beri geçen süre
            sure_s = sum(x['sure'] for x in ak[j:] if x['sahne'] == a['sahne'] and x['bas'] >= ak[j]['bas'])
            konusma = float(zarf[min(len(zarf) - 1, int(t * FPS))]) if u < a['ses'] + 0.05 else 0.0
            c = dict(a, konusma=konusma, sure=sure_s)
            im = CIZ[a['sahne']](us, b, c)
            if u < 0.25 and i > 0 and ak[i - 1]['sahne'] != a['sahne']:
                o = ak[i - 1]
                k = i - 1
                while k > 0 and ak[k - 1]['sahne'] == o['sahne']:
                    k -= 1
                onceki = CIZ[o['sahne']](o['bas'] + o['sure'] - ak[k]['bas'], b, dict(o, konusma=0.0))
                im = Image.blend(onceki.convert('RGB'), im.convert('RGB'), ease(u / 0.25))
            im = ust_bant(im, b)
            yer = KONUSAN_YER.get(a['kim'], {}).get(a['sahne'])
            if yer:
                im = balon(im, yer[0], yer[1], a['metin'], 'sol' if yer[0] < W / 2 else 'sag', u)
            elif a['sahne'] != 'acilis' or u > 0.6:
                im = altyazi(im, a['metin'], u)
            return im.convert('RGB')


def ses_kur(b, ak, toplam, yol):
    sr = 44100
    an = np.zeros(int(toplam * sr) + sr, dtype=np.float32)
    for a in ak:
        with wave.open(a['dosya']) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
            fr = w.getframerate()
        if fr != sr:
            x = np.interp(np.arange(0, len(x), fr / sr), np.arange(len(x)), x).astype(np.float32)
        i = int(a['bas'] * sr); an[i:i + len(x)] += x[:len(an) - i]
    olay = [(0.1, 'zil')]
    for i, a in enumerate(ak[1:], 1):
        if a['sahne'] != ak[i - 1]['sahne']:
            olay.append((a['bas'] - 0.1, 'whoosh'))
    cark = next((a for a in ak if a['sahne'] == 'cark'), None)
    if cark:
        olay += [(cark['bas'] + 0.2 + j * 0.07, 'pop') for j in range(len(b['kelime']))]
    ses.muzik(yol + '.m.wav', toplam, tohum=f"hikaye2-{b['no']}", olaylar=olay, muzik_seviye=0.3)
    with wave.open(yol + '.m.wav') as w:
        ch = w.getnchannels(); m = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768; msr = w.getframerate()
    m = m.reshape(-1, ch).mean(axis=1) if ch > 1 else m
    if msr != sr:
        m = np.interp(np.arange(0, len(m), msr / sr), np.arange(len(m)), m).astype(np.float32)
    n = min(len(an), len(m))
    zarf = np.convolve((np.abs(an[:n]) > 0.015).astype(np.float32), np.ones(6615) / 6615, mode='same')
    mix = an[:n] * 1.1 + m[:n] * (1 - 0.6 * np.clip(zarf * 3, 0, 1))
    mix = np.clip(mix / max(1.0, np.abs(mix).max() / 0.95), -1, 1)
    with wave.open(yol, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    os.remove(yol + '.m.wav')


def render(b, cikti):
    ak, toplam = plan(b); zarf = zarf_hesapla(ak, toplam)
    wav = cikti[:-4] + '.wav'; ses_kur(b, ak, toplam, wav)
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
        ak, toplam = plan(b); zarf = zarf_hesapla(ak, toplam)
        for zz in sys.argv[sys.argv.index('--kare') + 1].split(','):
            kare(b, ak, zarf, float(zz)).save(f'{sys.argv[2]}-{zz}.jpg', quality=85)
        print('süre', round(toplam, 1), [(a['sahne'], round(a['bas'], 1)) for a in ak])
    else:
        render(b, sys.argv[2])
