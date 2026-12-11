import os
CITIES = os.environ.get("CITIES") or next((p for p in ("/mnt/user-data/uploads/harfingo/assets/cities", os.path.expanduser("~/harfingo-flutter/harfingo/assets/cities"), "/home/claude/harfingo-flutter/harfingo/assets/cities") if os.path.isdir(p)), "/home/claude/harfingo-flutter/harfingo/assets/cities")
LOGO_PATH = os.environ.get("LOGO", "/mnt/user-data/uploads/harfingo/assets/logo.png")
# Harfingo tanıtım videosu: ortak çizim yardımcıları (1080x1920, 30 fps)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, functools

W, H, FPS = 1080, 1920, 30
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
FM = '/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
BG1, BG2, DEEP = (15, 43, 91), (23, 64, 127), (10, 31, 68)
GOLD, GOLD2, TQ, TILE, INK, MUTED, RED = (242, 182, 50), (255, 215, 106), (43, 179, 168), (251, 244, 228), (22, 38, 74), (174, 189, 219), (226, 87, 76)
REG = [(46, 120, 183), (43, 179, 168), (240, 138, 75), (217, 164, 65), (63, 143, 90), (122, 140, 176), (194, 106, 61)]

@functools.lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(FB if bold else FM, size)

def ease(t):  # 0..1 -> 0..1 yumuşak
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def back(t):  # hafif zıplayan giriş
    t = max(0.0, min(1.0, t)); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))

@functools.lru_cache(None)
def background():
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(BG1[i] + (BG2[i] - BG1[i]) * t) for i in range(3)))
    dots = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(dots)
    for y in range(0, H, 46):
        for x in range((y // 46 % 2) * 23, W, 46):
            dd.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, 18))
    im.paste(dots, (0, 0), dots)
    return im

def text_center(d, cx, y, s, size, fill, bold=True, stroke=0, stroke_fill=None):
    f = font(size, bold)
    w = d.textlength(s, font=f)
    d.text((cx - w / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return w

def caption(im, lines, t, y0=150):
    """Üst başlık: satırlar sırayla aşağıdan kayarak gelir. lines: [(metin, renk, boyut)]"""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    y = y0
    for i, (s, col, size) in enumerate(lines):
        k = ease((t - i * 0.12) / 0.35)
        if k > 0:
            a = int(255 * k)
            off = int((1 - k) * 40)
            text_center(d, W / 2, y + off, s, size, col + (a,), stroke=6, stroke_fill=(10, 31, 68, a))
        y += int(size * 1.22)
    im.paste(layer, (0, 0), layer)

# ---- telefon çerçevesi ----
PX, PY, PW, PH = 165, 560, 750, 1300   # dış çerçeve
SX, SY, SW, SH = 185, 580, 710, 1260   # ekran

@functools.lru_cache(None)
def phone_frame():
    fr = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle([PX + 10, PY + 30, PX + PW + 10, PY + PH + 30], 80, fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(28))
    fr = Image.alpha_composite(sh, fr); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 80, fill=(18, 20, 28, 255))
    d.rounded_rectangle([PX + 4, PY + 4, PX + PW - 4, PY + PH - 4], 76, outline=(70, 76, 92, 255), width=3)
    return fr

@functools.lru_cache(None)
def screen_mask():
    m = Image.new('L', (SW, SH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, SW, SH], 62, fill=255)
    return m

def put_phone(im, screen, dy=0):
    fr = phone_frame()
    if dy:
        fr2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fr2.paste(fr, (0, dy), fr); fr = fr2
    im.paste(fr, (0, 0), fr)
    im.paste(screen.convert('RGB'), (SX, SY + dy), screen_mask())
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([W / 2 - 70, SY + dy + 14, W / 2 + 70, SY + dy + 44], 15, fill=(18, 20, 28))  # kamera çentiği

def app_bg():
    s = Image.new('RGB', (SW, SH)); d = ImageDraw.Draw(s)
    for y in range(SH):
        t = y / SH
        d.line([(0, y), (SW, y)], fill=tuple(int(BG1[i] + (BG2[i] - BG1[i]) * t) for i in range(3)))
    return s

def star(d, cx, cy, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def coin(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(201, 140, 20))
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], fill=GOLD)

def pill(d, x, y, w, h, fill, text=None, tcol=(255, 255, 255), size=26):
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill=fill)
    if text:
        f = font(size)
        tw = d.textlength(text, font=f)
        d.text((x + (w - tw) / 2, y + (h - size * 1.25) / 2), text, font=f, fill=tcol)

@functools.lru_cache(None)
def city(plate, w, h):
    im = Image.open(os.path.join(CITIES, f'{plate}.webp')).convert('RGB')
    return im.resize((w, h), Image.LANCZOS)
