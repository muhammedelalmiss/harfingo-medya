"""SIFIRINCI HAT — sinematik hikâye Reels'i (1080x1920, 30 fps).

Yapay zekâ sahne görselleri (Gemini görüntü) + Chirp seslendirme üzerine: kamera hareketi (yakınlaşma/kaydırma),
sarsıntı, ışık titremesi, kırmızı alarm nabzı, film greni, kelime kelime vurgulu altyazı, deyim kartı,
tuzak harfli harf karoları, geri sayım, SOL/SAĞ seçim ekranı, yorum çağrısı ve ses tasarımı
(uğultu, fren çığlığı, alarm, kalp atışı, kapı tıslaması, gerilim vuruşları; anons sesi hoparlör filtresinden geçer).

bolum.json: {"gorsel": "<klasör>", "ses": "<klasör>", "deyim": ["NALINCI", "GİBİ KENDİNE YONTMAK"], "kelime": "KESERİ",
             "tuzak": "TA", "sol": "SERVİS TÜNELİ", "sag": "SU BASMIŞ PERON",
             "plan": [{"g": "k01", "efekt": ["sarsinti", "kivilcim"], "zoom": [1.15, 1.0]}, ...]}  (her seslendirme satırına bir plan)
Çalıştır: python3 tools/sifir_hat.py bolum.json cikti.mp4 [--kare 1,5,9]
"""
import json, math, os, random, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
FX = '/usr/share/fonts/truetype/google-fonts/Poppins-ExtraBold.ttf'
if not os.path.exists(FX):
    FX = FB
ALTIN = (242, 182, 50); KREM = (251, 244, 228); LACI = (22, 38, 74); KIRMIZI = (225, 45, 45)
BOSLUK = 0.18
SON = 1.6
_f = {}


def font(n, x=False):
    k = (n, x)
    if k not in _f:
        _f[k] = ImageFont.truetype(FX if x else FB, n)
    return _f[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t); return t * t * (3 - 2 * t)


def back(t):
    t = clamp(t); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


# ---------------------------------------------------------------- görseller
_kaynak = {}


def kaynak(b, ad):
    """Görseli 1.3x büyüklükte (kamera hareketi payı) BGR olarak hazırla."""
    if ad not in _kaynak:
        yol = next(os.path.join(k, ad + '.png') for k in b['gorsel'] if os.path.exists(os.path.join(k, ad + '.png')))
        im = cv2.imread(yol)
        sw, sh = int(W * 1.3), int(H * 1.3)
        oran = max(sw / im.shape[1], sh / im.shape[0])
        im = cv2.resize(im, (int(im.shape[1] * oran) + 1, int(im.shape[0] * oran) + 1), interpolation=cv2.INTER_LANCZOS4)
        y0 = (im.shape[0] - sh) // 2; x0 = (im.shape[1] - sw) // 2
        im = im[y0:y0 + sh, x0:x0 + sw]
        im = cv2.addWeighted(im, 1.25, cv2.GaussianBlur(im, (0, 0), 2.2), -0.25, 0)   # hafif keskinleştirme
        _kaynak[ad] = im
    return _kaynak[ad]


def kamera(src, z, cx=0.5, cy=0.5, dx=0.0, dy=0.0, aci=0.0):
    """z: 1.0 = tam kare (kaynağın 1/1.3'ü), daha büyük = yakın. cx, cy: odak (0..1)."""
    sh, sw = src.shape[:2]
    olcek = (W / sw) * 1.3 * z
    ox, oy = cx * sw, cy * sh
    M = cv2.getRotationMatrix2D((ox, oy), aci, olcek)
    M[0, 2] += W / 2 - ox + dx
    M[1, 2] += H / 2 - oy + dy
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_vin = None


def vinyet():
    global _vin
    if _vin is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        m = np.clip(1.0 - 0.55 * np.clip(r - 0.55, 0, 1) ** 1.4, 0.35, 1)
        _vin = cv2.merge([m, m, m])
    return _vin


_gren = None


def gren(i):
    global _gren
    if _gren is None:
        r = np.random.default_rng(5)
        _gren = [cv2.resize(r.normal(0, 9, (H // 2, W // 2)).astype(np.float32), (W, H)) for _ in range(6)]
    return _gren[i % 6]


def kivilcim_katmani(t, tohum=3):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    r = random.Random(tohum)
    for _ in range(70):
        x0 = r.uniform(200, 900); y0 = r.uniform(1300, 1750); vx = r.uniform(-900, 900); vy = r.uniform(-1300, -300)
        faz = r.uniform(0, 0.8); q = (t + faz) % 0.8
        x = x0 + vx * q; y = y0 + vy * q + 1500 * q * q
        a = int(255 * (1 - q / 0.8))
        d.line([(x, y), (x - vx * 0.02, y - (vy + 3000 * q) * 0.02)], fill=(255, 200, 90, a), width=4)
    return L


# ---------------------------------------------------------------- yazı katmanları
def text_c(d, x, y, s, n, renk, x_=True, kontur=0, kr=(0, 0, 0)):
    f = font(n, x_); w = d.textlength(s, font=f)
    d.text((x - w / 2, y), s, font=f, fill=renk, stroke_width=kontur, stroke_fill=kr)


def karo(d, cx, cy, s, h, renk=KREM, yazi=LACI, a=255, parilti=0.0):
    if parilti:
        for k in range(4, 0, -1):
            e = s * 0.1 * k
            d.rounded_rectangle([cx - s / 2 - e, cy - s / 2 - e, cx + s / 2 + e, cy + s / 2 + e], int(s * 0.25 + e),
                                fill=(255, 200, 80, int(28 * parilti)))
    d.rounded_rectangle([cx - s / 2, cy - s / 2 + s * 0.07, cx + s / 2, cy + s / 2 + s * 0.07], int(s * 0.22), fill=(150, 110, 40, a))
    d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], int(s * 0.22), fill=renk + (a,))
    if h:
        f = font(int(s * 0.62), True); w = d.textlength(h, font=f)
        d.text((cx - w / 2, cy - s * 0.47), h, font=f, fill=yazi + (a,))


def deyim_karti(d, b, u, y=330, k_olcek=1.0):
    """Ekranda beliren deyim: NALINCI ▢▢▢▢▢▢ GİBİ KENDİNE YONTMAK"""
    k = back(clamp(u / 0.45)) * k_olcek
    if k <= 0.02:
        return
    a = int(255 * clamp(u / 0.3))
    gen = 980 * k; yuk = 390 * k
    d.rounded_rectangle([W / 2 - gen / 2, y, W / 2 + gen / 2, y + yuk], int(36 * k), fill=(12, 8, 6, int(215 * a / 255)),
                        outline=(255, 170, 60, a), width=max(2, int(5 * k)))
    if k < 0.85 * k_olcek:
        return
    text_c(d, W / 2, y + 22 * k_olcek, b['deyim'][0], int(64 * k_olcek), (255, 205, 120, a))
    n = len(b['kelime']); s = 86 * k_olcek; ara = 18 * k_olcek
    x0 = W / 2 - (n * s + (n - 1) * ara) / 2 + s / 2
    for i in range(n):
        kk = back(clamp((u - 0.35 - i * 0.07) / 0.3))
        if kk > 0.02:
            karo(d, x0 + i * (s + ara), y + 195 * k_olcek, s * min(kk, 1.0), '', renk=(255, 236, 190), a=a)
    text_c(d, W / 2, y + 268 * k_olcek, b['deyim'][1], int(54 * k_olcek), (255, 205, 120, a))


def harfler(d, b, u, cy=1050):
    """Kelimenin karışık harfleri + tuzaklar; tuzaklar kırmızıya döner ve düşer."""
    hl = list(b['karisik'])
    n = len(hl); R = 330
    for i, h in enumerate(hl):
        a0 = -math.pi / 2 + i * 2 * math.pi / n + u * 0.15
        k = back(clamp((u - 0.1 - i * 0.06) / 0.35))
        if k <= 0.02:
            continue
        x = W / 2 + math.cos(a0) * R; y = cy + math.sin(a0) * R * 0.8
        tuzak = h in b['tuzak'] and i in b.get('tuzak_i', [])
        q = clamp((u - 2.0) / 0.6) if tuzak else 0
        renk = tuple(int(KREM[j] + (KIRMIZI[j] - KREM[j]) * q) for j in range(3))
        if q >= 1:
            dus = (u - 2.6)
            y += 900 * dus * dus; x += 60 * dus
            if y > H + 100:
                continue
        karo(d, x, y, 130 * k, h, renk=renk, yazi=(255, 255, 255) if q > 0.5 else LACI, parilti=0.8 if not tuzak else 0)


def sayac(d, kalan, u, y=230):
    k = back(clamp(u / 0.3))
    if k <= 0.02:
        return
    s = f"00:{max(0, int(kalan)):02d}"
    nabiz = 1 + 0.06 * max(0, math.sin(u * 2 * math.pi))
    gen = 330 * k * nabiz
    d.rounded_rectangle([W / 2 - gen / 2, y, W / 2 + gen / 2, y + 100], 50, fill=(180, 15, 20, 235), outline=(255, 120, 120, 255), width=4)
    if k > 0.9:
        text_c(d, W / 2, y + 6, s, int(68 * nabiz), (255, 255, 255))


def altyazi(d, metin, u, sure, kim, y=1500):
    """Kelime kelime vurgulu altyazı (seslendirme süresine orantılı)."""
    kelimeler = metin.split(); n = len(kelimeler)
    f = font(62, True)
    satirlar, cur = [], []
    for k in kelimeler:
        t = ' '.join(cur + [k])
        if d.textlength(t, font=f) > 900 and cur:
            satirlar.append(cur); cur = [k]
        else:
            cur.append(k)
    if cur:
        satirlar.append(cur)
    agirlik = [len(k) + 2 for k in kelimeler]; top = sum(agirlik)
    sinir, acc = [], 0
    for a in agirlik:
        acc += a; sinir.append(acc / top * sure)
    aktif = next((i for i, s in enumerate(sinir) if u < s), n - 1)
    a = int(255 * clamp(u / 0.15))
    if kim == 'anons':
        etiket = '📢 ANONS'
        text_c(d, W / 2, y - 80, 'ANONS', 40, (255, 120, 120, a), kontur=3)
    elif kim == 'kerem':
        text_c(d, W / 2, y - 80, 'KEREM', 40, (255, 205, 120, a), kontur=3)
    j = 0
    for si, sat in enumerate(satirlar):
        wsum = d.textlength(' '.join(sat), font=f)
        x = W / 2 - wsum / 2; yy = y + si * 82
        for k in sat:
            renk = (255, 214, 90, a) if j == aktif else ((255, 255, 255, a) if j < aktif else (255, 255, 255, int(a * 0.55)))
            d.text((x, yy), k, font=f, fill=renk, stroke_width=6, stroke_fill=(0, 0, 0, a))
            x += d.textlength(k + ' ', font=f); j += 1


def ust_bant(d, b):
    s = f"SIFIRINCI HAT · BÖLÜM {b['no']}"
    f = font(30, True); w = d.textlength(s, font=f) + 60
    d.rounded_rectangle([(W - w) / 2, 100, (W + w) / 2, 158], 29, fill=(180, 15, 20, 220))
    d.text(((W - w) / 2 + 30, 108), s, font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- plan ve zamanlama
def zamanla(b):
    bilgi = json.load(open(os.path.join(b['ses'], 'bilgi.json'), encoding='utf-8'))['satirlar']
    t = 0.15; ak = []
    for i, s in enumerate(bilgi):
        p = b['plan'][i]
        sure = s['sure'] + BOSLUK + p.get('ek', 0) + (SON if i == len(bilgi) - 1 else 0)
        ak.append(dict(p, bas=t, sure=sure, ses=s['sure'], metin=s['metin'], kim=s.get('kim', 'anlatici'),
                       dosya=os.path.join(b['ses'], s['dosya'])))
        t += sure
    return ak, t


def sahne(b, a, u, t, i_kare):
    efekt = a.get('efekt', [])
    q = clamp(u / a['sure'])
    if a['g'] == 'bolunmus':
        sol = kamera(kaynak(b, b['bol'][0]), 1.05 + 0.08 * q, 0.5, 0.5)
        sag = kamera(kaynak(b, b['bol'][1]), 1.13 - 0.08 * q, 0.5, 0.5)
        k = ease(clamp(u / 0.6))
        orta = int(W / 2)
        im = sag.copy()
        gs = int(W * (1 - k) + orta * k)
        im[:, :gs] = sol[:, W // 2 - gs // 2: W // 2 - gs // 2 + gs] if gs > 0 else im[:, :0]
        cv2.line(im, (gs, 0), (gs, H), (255, 255, 255), 6)
    else:
        z0, z1 = a.get('zoom', (1.0, 1.1))
        cx0, cy0, cx1, cy1 = a.get('odak', (0.5, 0.5, 0.5, 0.5))
        z = z0 + (z1 - z0) * ease(q)
        cx = cx0 + (cx1 - cx0) * ease(q); cy = cy0 + (cy1 - cy0) * ease(q)
        dx = dy = aci = 0.0
        if 'sarsinti' in efekt:
            g = a.get('sarsinti', 22) * (1 - 0.7 * q)
            r = random.Random(i_kare)
            dx, dy, aci = r.uniform(-g, g), r.uniform(-g, g), r.uniform(-0.6, 0.6) * g / 22
        if 'egik' in efekt:
            aci += 4 + math.sin(t * 1.3) * 1.5
        im = kamera(kaynak(b, a['g']), z, cx, cy, dx, dy, aci)
    imf = im.astype(np.float32)
    parlak = 1.0
    if 'titreme' in efekt:
        r = random.Random(i_kare // 2)
        parlak *= 0.35 if r.random() < 0.22 else (0.85 + 0.15 * r.random())
    if 'karanlik' in efekt:
        parlak *= 0.75
    imf *= parlak
    if 'alarm' in efekt:
        nab = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.0)
        imf[:, :, 2] += 40 * nab; imf[:, :, :2] *= (1 - 0.12 * nab)
    imf *= vinyet()
    imf += gren(i_kare)[:, :, None]
    im = np.clip(imf, 0, 255).astype(np.uint8)
    if 'flas' in efekt and u < 0.12:
        im = cv2.addWeighted(im, 1 - (1 - u / 0.12), np.full_like(im, 255), 1 - u / 0.12, 0)
    return im


def kaplama(b, a, u, t):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    ef = a.get('efekt', [])
    if 'kivilcim' in ef:
        L.alpha_composite(kivilcim_katmani(t))
        d = ImageDraw.Draw(L)
    kat = a.get('katman', [])
    if 'kanca' in kat:
        k = back(clamp((u - 0.15) / 0.4))
        if k > 0.05:
            text_c(d, W / 2, 620, 'BU METRO', int(120 * k), (255, 255, 255), kontur=8)
            text_c(d, W / 2, 760, 'BİR DEYİM', int(120 * k), (255, 205, 90), kontur=8)
            text_c(d, W / 2, 900, 'YÜZÜNDEN DURDU', int(96 * k), (255, 255, 255), kontur=8)
    if 'deyim' in kat:
        deyim_karti(d, b, u)
    if 'deyim_kucuk' in kat:
        deyim_karti(d, b, 10, y=200, k_olcek=0.72)
    if 'harfler' in kat:
        harfler(d, b, u)
    if 'sayac' in kat:
        kalan = 60 - (t - b['_sayac_bas'])
        sayac(d, kalan, t - b['_sayac_bas'], 500 if 'deyim_kucuk' in kat else 230)
    if 'sonuc' in kat:   # önceki bölümün seyirci oyu + dünkü kelime
        oy = b.get('oy') or {}; sol, sag = oy.get('sol', 0), oy.get('sag', 0); top = max(1, sol + sag)
        k = back(clamp(u / 0.4))
        if k > 0.05:
            gen = 940 * k
            d.rounded_rectangle([W / 2 - gen / 2, 230, W / 2 + gen / 2, 640], 40, fill=(8, 8, 12, 225), outline=(255, 205, 90, 255), width=5)
        if k > 0.9:
            if sol + sag == 0:   # oy yok/okunamadı: Kerem kendisi seçti
                text_c(d, W / 2, 255, 'KEREM KARAR VERDİ', 62, (255, 205, 90))
                text_c(d, W / 2, 360, b.get('secilen', ''), 58, (255, 255, 255))
            for i, (ad, n) in enumerate((('SOL', sol), ('SAĞ', sag)) if sol + sag else ()):
                y = 370 + i * 90; oran = n / top; dol = clamp((u - 0.4) / 0.8) * oran
                d.rounded_rectangle([170, y, 910, y + 64], 32, fill=(40, 40, 48, 255))
                if dol > 0.02:
                    d.rounded_rectangle([170, y, 170 + 740 * dol, y + 64], 32, fill=(255, 205, 90, 255) if n >= max(sol, sag) else (150, 150, 160, 255))
                d.text((195, y + 6), ad, font=font(40, True), fill=(20, 20, 24))
                yz = f'%{round(100 * oran)}'; d.text((890 - d.textlength(yz, font=font(40, True)), y + 6), yz, font=font(40, True), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
            if b.get('dun_kelime'):
                text_c(d, W / 2, 560, f"Dünkü kelime: {b['dun_kelime']}", 46, (255, 255, 255))
    if 'yolcular' in kat:   # önceki bölümü ilk bilen 3 kişi
        k = back(clamp(u / 0.4))
        if k > 0.05:
            gen = 900 * k
            d.rounded_rectangle([W / 2 - gen / 2, 240, W / 2 + gen / 2, 700], 30, fill=(245, 236, 210, 240), outline=(120, 90, 40, 255), width=6)
        if k > 0.9:
            text_c(d, W / 2, 262, 'YOLCU LİSTESİ', 64, (120, 30, 20))
            d.line([(150, 350), (930, 350)], fill=(120, 90, 40), width=4)
            yl = b.get('yolcular') or []
            if not yl:
                text_c(d, W / 2, 440, 'Dün kimse bulamadı…', 52, (40, 30, 20))
                text_c(d, W / 2, 520, 'Anons güldü.', 52, (150, 30, 30))
            for i, ad in enumerate(yl[:3]):
                kk = clamp((u - 0.5 - i * 0.4) / 0.3)
                if kk > 0:
                    yy = 380 + i * 100
                    d.text((170, yy), f'{i + 1}.', font=font(56, True), fill=(150, 30, 30, int(255 * kk)))
                    d.text((260, yy), '@' + ad[:22], font=font(56, True), fill=(30, 25, 20, int(255 * kk)))
    if 'secim' in kat:
        for i, (yazi, alt, x) in enumerate((('SOL', b['sol'], 270), ('SAĞ', b['sag'], 810))):
            k = back(clamp((u - 0.5 - i * 0.35) / 0.4))
            if k <= 0.05:
                continue
            gen = 400 * k
            d.rounded_rectangle([x - gen / 2, 1080, x + gen / 2, 1230], 40, fill=(10, 10, 14, 225), outline=(255, 205, 90, 255), width=5)
            if k > 0.9:
                text_c(d, x, 1090, yazi, 78, (255, 205, 90))
                text_c(d, x, 1250, alt, 44, (255, 255, 255), kontur=5)
    if 'cagri' in kat:
        k = back(clamp(u / 0.4))
        if k > 0.05:
            gen = 940 * k
            d.rounded_rectangle([W / 2 - gen / 2, 250, W / 2 + gen / 2, 700], 44, fill=(8, 8, 12, 225), outline=(255, 205, 90, 255), width=5)
        if k > 0.9:
            text_c(d, W / 2, 280, 'YORUMA YAZ', 70, (255, 205, 90))
            n = len(b['kelime']); s = 74
            x0 = W / 2 - (n * s + (n - 1) * 12) / 2 + s / 2
            for i in range(n):
                karo(d, x0 + i * (s + 12), 420, s, '', renk=(255, 236, 190))
            text_c(d, W / 2, 470, '+  SOL ya da SAĞ', 54, (255, 255, 255))
            text_c(d, W / 2, 555, 'Takip et · Beğen · Yorumla', 44, (255, 255, 255))
            text_c(d, W / 2, 620, 'İlk bilen 3 kişi yolcu listesinde!', 40, (255, 205, 90))
    if 'secim' in kat or 'cagri' in kat or 'kanca' not in kat:
        ust_bant(d, b)
    if a['kim'] and not ('kanca' in kat and u < 1.6):
        altyazi(d, a['metin'], u, a['ses'], a['kim'], y=a.get('altyazi_y', 1500))
    return L


def kare(b, ak, t, i_kare):
    for i, a in enumerate(ak):
        if t < a['bas'] + a['sure'] or i == len(ak) - 1:
            u = max(0.0, t - a['bas'])
            im = sahne(b, a, u, t, i_kare)
            gecis = a.get('gecis', 0.25)
            if i > 0 and u < gecis and ak[i - 1]['g'] != a['g']:
                o = ak[i - 1]
                eski = sahne(b, o, o['sure'] + u, t, i_kare)
                k = ease(u / gecis)
                if a.get('karart'):
                    im = cv2.addWeighted(eski, max(0, 1 - 2 * k), im, max(0, 2 * k - 1), 0)
                else:
                    im = cv2.addWeighted(eski, 1 - k, im, k, 0)
            L = kaplama(b, a, u, t)
            rgb = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).convert('RGBA')
            rgb.alpha_composite(L)
            return rgb.convert('RGB')


# ---------------------------------------------------------------- ses tasarımı
SR = 44100


def wav_oku(yol):
    with wave.open(yol) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        fr = w.getframerate()
    if fr != SR:
        x = np.interp(np.arange(0, len(x), fr / SR), np.arange(len(x)), x).astype(np.float32)
    return x


def bant(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x)).astype(np.float32)


def hoparlor(x):
    y = bant(x, 350, 3400)
    y = np.tanh(y * 2.5) / 1.6
    out = y.copy()
    for gec, g in ((0.09, 0.35), (0.19, 0.2), (0.31, 0.1)):   # tünel yankısı
        n = int(gec * SR); out[n:] += y[:-n] * g
    return out


def gurultu(n, r):
    return r.standard_normal(n).astype(np.float32)


def ses_tasarim(b, ak, toplam, yol):
    r = np.random.default_rng(7)
    N = int((toplam + 0.5) * SR); mix = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
    t = np.arange(N) / SR

    def koy(buf, bas, x, g=1.0):
        i = int(bas * SR); j = min(N, i + len(x))
        if i < N:
            buf[i:j] += x[:j - i] * g
    # anlatım
    for a in ak:
        x = wav_oku(a['dosya'])
        if a['kim'] == 'anons':
            x = hoparlor(x) * 1.3
        koy(mix, a['bas'], x, 1.0)
    # metro uğultusu (duruşa kadar), sonra ürkütücü drone
    dur = ak[2]['bas']
    ugul = bant(gurultu(N, r), 40, 400) * 0.5 + 0.12 * np.sin(2 * np.pi * 55 * t)
    ugul *= np.clip((dur + 0.4 - t) / 0.8, 0, 1) * np.clip(t / 0.3, 0, 1) * (t > ak[1]['bas'] - 0.3)
    fx += ugul * 0.5
    drone = (np.sin(2 * np.pi * 41.2 * t) + 0.6 * np.sin(2 * np.pi * 61.7 * t + 0.4 * np.sin(2 * np.pi * 0.11 * t))
             + 0.35 * np.sin(2 * np.pi * 82.4 * t * (1 + 0.003 * np.sin(2 * np.pi * 0.07 * t))))
    drone *= np.clip((t - ak[3]['bas']) / 3, 0, 1) * 0.11
    fx += drone.astype(np.float32)
    # fren çığlığı (kanca) ve ikinci duruş
    def fren(sure, g):
        n = int(sure * SR); tt = np.arange(n) / SR
        f0 = 2600 - 900 * tt / sure
        s = np.sin(2 * np.pi * np.cumsum(f0) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f0 * 1.51) / SR)
        s = s * (0.5 + 0.5 * bant(gurultu(n, r), 1500, 6000) * 3)
        return (s * np.clip(tt / 0.05, 0, 1) * np.clip((sure - tt) / 0.6, 0, 1) * g).astype(np.float32)
    koy(fx, 0.05, fren(2.2, 0.22))
    koy(fx, dur - 0.1, fren(1.8, 0.2))
    # vuruşlar (sahne geçişlerinde derin "boom")
    def boom(g=1.0):
        n = int(1.6 * SR); tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * (48 + 60 * np.exp(-tt * 9)) * tt) * np.exp(-tt * 2.6) * g
                + bant(gurultu(n, r), 30, 300) * np.exp(-tt * 6) * 0.5 * g).astype(np.float32)
    for a in ak:
        if a.get('vurus'):
            koy(fx, a['bas'] - 0.05, boom(0.55))
    # alarm bip (anons satırlarında hafif), kalp atışı (sayaç)
    for a in ak:
        if a['kim'] == 'anons':
            n = int(0.18 * SR); tt = np.arange(n) / SR
            bip = (np.sign(np.sin(2 * np.pi * 880 * tt)) * 0.06 * np.clip((0.18 - tt) / 0.03, 0, 1)).astype(np.float32)
            for k in range(2):
                koy(fx, a['bas'] - 0.55 + k * 0.25, bip)
    sb = b['_sayac_bas']
    n = int(0.25 * SR); tt = np.arange(n) / SR
    kalp = (np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 22)).astype(np.float32)
    tk = sb
    while tk < ak[-2]['bas']:
        koy(fx, tk, kalp, 0.55); koy(fx, tk + 0.22, kalp, 0.4)
        tk += 0.85 - 0.25 * clamp((tk - sb) / 15)
    # kapı tıslaması
    for a in ak:
        if 'kapi' in a.get('efekt', []):
            n = int(1.4 * SR); tt = np.arange(n) / SR
            koy(fx, a['bas'] + 0.2, bant(gurultu(n, r), 2000, 9000) * np.exp(-tt * 1.8) * 0.18)
    # su damlaları (bölünmüş sahne)
    for a in ak:
        if a['g'] == 'bolunmus':
            for k in range(8):
                n = int(0.12 * SR); tt = np.arange(n) / SR
                koy(fx, a['bas'] + 0.3 + k * 0.7, (np.sin(2 * np.pi * (1200 - 4000 * tt) * tt) * np.exp(-tt * 40) * 0.08).astype(np.float32))
    # gerilim melodisi: alçak piyano benzeri notalar
    notlar = [55, 58.27, 55, 51.91, 55, 61.74, 58.27, 55]
    tk = ak[3]['bas']; i = 0
    while tk < toplam - 1:
        f = notlar[i % len(notlar)] * 4
        n = int(2.4 * SR); tt = np.arange(n) / SR
        nota = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 1.6) * 0.045
        koy(fx, tk, nota.astype(np.float32)); tk += 1.2; i += 1
    # konuşma sırasında efektleri kıs (ducking)
    zarf = np.convolve((np.abs(mix) > 0.02).astype(np.float32), np.ones(8820) / 8820, mode='same')
    son = mix * 1.15 + fx * (1 - 0.45 * np.clip(zarf * 3, 0, 1))
    son = np.tanh(son * 1.1) / np.tanh(1.1)
    son = son / max(1e-6, np.abs(son).max()) * 0.93
    with wave.open(yol, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((son * 32767).astype(np.int16).tobytes())


def hazirla(yol):
    b = json.load(open(yol, encoding='utf-8'))
    kok = os.path.dirname(os.path.abspath(yol))
    b['gorsel'] = [g if os.path.isabs(g) else os.path.join(kok, g) for g in (b['gorsel'] if isinstance(b['gorsel'], list) else [b['gorsel']])]
    if not os.path.isabs(b['ses']):
        b['ses'] = os.path.join(kok, b['ses'])
    ak, toplam = zamanla(b)
    b['_sayac_bas'] = next(a['bas'] for a in ak if 'sayac' in a.get('katman', []))
    return b, ak, toplam


def render(b, ak, toplam, cikti):
    wav = cikti[:-4] + '.wav'; ses_tasarim(b, ak, toplam, wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-shortest', '-c:v', 'libx264', '-crf', '23', '-maxrate', '4.5M', '-bufsize', '9M', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', cikti + '.tmp.mp4'], stdin=subprocess.PIPE)
    for f in range(int(toplam * FPS)):
        p.stdin.write(kare(b, ak, f / FPS, f).tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(cikti + '.tmp.mp4', cikti); os.remove(wav)


if __name__ == '__main__':
    b, ak, toplam = hazirla(sys.argv[1])
    if '--kare' in sys.argv:
        for zz in sys.argv[sys.argv.index('--kare') + 1].split(','):
            kare(b, ak, float(zz), int(float(zz) * FPS)).save(f'{sys.argv[2]}-{zz}.jpg', quality=85)
        print('süre', round(toplam, 1), [(a['g'], round(a['bas'], 1)) for a in ak])
    else:
        render(b, ak, toplam, sys.argv[2])
