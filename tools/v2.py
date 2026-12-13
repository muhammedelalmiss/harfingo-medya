"""Harfingo Instagram şablonları v2 — 'zor soru' formatı ve daha özenli düzen.

Türler (gun.json içinde "kind"):
  hard       : 1080x1350 gönderi. Gizli görsel + 3 kademeli ipucu + boş harf kutuları.
               {"kind":"hard","no":4,"plate":63,"title":"Şanlıurfa","clues":["...","...","..."],"answer":"HARRAN","hint":"6 harf"}
  hardstory  : 1080x1920 story sürümü. Aynı alanlar (+ "note").
  answer     : 1080x1920 sabah story'si. {"kind":"answer","items":[{"word":"HARRAN","plate":63,"fact":"..."}],"next":"Bugünün sorusu 21:00'de"}
  info       : 1080x1920 metin story'si. {"kind":"info","kicker":"...","title":"...","lines":["...","..."],"button":"..."}
  cover2     : 1080x1350 kapak (taşmayan hap). cover ile aynı alanlar.
  challenge2 : 13 sn Reels — 7 harf, 5 kelime, 5 sn geri sayım.
               {"kind":"challenge2","letters":"SERAMİK","words":["SERAMİK","MERAK",...],"plate":34}
Harf kutularında boşluk ' ' kelime arası demektir.
"""
import math, os, subprocess
import ses
from PIL import Image, ImageDraw, ImageFilter
from common import *

LOGO = None
def _logo():
    global LOGO
    if LOGO is None: LOGO = Image.open(LOGO_PATH).convert('RGBA')
    return LOGO

NAVY = (8, 22, 52)
FLAME = (255, 120, 70)

def base(h):
    """Derin lacivert degrade + köşe karartma + ince nokta dokusu."""
    im = background().crop((0, (1920 - h) // 2, 1080, (1920 - h) // 2 + h)).convert('RGBA')
    v = Image.new('L', (W // 4, h // 4), 0); dv = ImageDraw.Draw(v)
    dv.ellipse([-W // 8, -h // 10, W // 4 + W // 8, h // 4 + h // 10], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(40)).resize((W, h))
    dark = Image.new('RGBA', (W, h), NAVY + (255,))
    im = Image.composite(im, dark, v.point(lambda p: 90 + p * 165 // 255))
    return im.convert('RGB')

def shadowed(im, card, x, y, r=34, blur=26, alpha=150):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    d.rounded_rectangle([x + 6, y + 18, x + card.size[0] + 6, y + card.size[1] + 18], r, fill=(0, 0, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    im.paste((0, 0, 0), (0, 0), sh.getchannel('A'))
    m = Image.new('L', card.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, card.size[0], card.size[1]], r, fill=255)
    im.paste(card.convert('RGBA'), (x, y), m)

def fit(d, s, size, maxw, bold=True):
    while d.textlength(s, font=font(size, bold)) > maxw and size > 20: size -= 2
    return size

def wrap(d, s, size, maxw, bold=False):
    words, lines, cur = s.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font(size, bold)) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def brand(im, d, y, small=False):
    s = 54 if small else 64
    lg = _logo().resize((s, s), Image.LANCZOS)
    label = '@harfingo'
    tw = d.textlength(label, font=font(34))
    x = W / 2 - (s + 14 + tw) / 2
    im.paste(lg, (int(x), int(y)), lg)
    d.text((x + s + 14, y + (s - 46) / 2), label, font=font(34), fill=(255, 255, 255, 230))

def badge(d, cx, y, text, fill=GOLD, tcol=INK, size=34, pad=34, h=64):
    w = d.textlength(text, font=font(size)) + 2 * pad
    d.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + h], h / 2, fill=fill)
    text_center(d, cx, y + (h - size * 1.3) / 2, text, size, tcol)
    return w

def difficulty(d, cx, y, n=5):
    text_center(d, cx - 120, y, 'ZORLUK', 30, MUTED)
    for i in range(5):
        x = cx - 20 + i * 44
        d.rounded_rectangle([x, y + 6, x + 34, y + 36], 9, fill=FLAME if i < n else (255, 255, 255, 40))

def mystery(plate, w, h):
    """Şehir görselini bulanıklaştırıp karartır, ortasına büyük soru işareti koyar."""
    c = city(plate, w // 4, h // 4).filter(ImageFilter.GaussianBlur(5)).resize((w, h), Image.BILINEAR).convert('RGBA')
    c.alpha_composite(Image.new('RGBA', (w, h), NAVY + (120,)))
    d = ImageDraw.Draw(c)
    text_center(d, w / 2, h / 2 - 225, '?', 260, (255, 255, 255, 235), stroke=8, stroke_fill=NAVY + (200,))
    return c

def tiles(d, cx, y, answer, maxw=980, hmax=118, reveal=False):
    n = len(answer); bw = min(hmax, maxw / n); bh = min(hmax, bw * 1.15)
    x0 = cx - n * bw / 2
    for i, ch in enumerate(answer):
        x = x0 + i * bw
        if ch == ' ': continue
        if reveal:
            d.rounded_rectangle([x + 5, y, x + bw - 5, y + bh], 16, fill=TILE)
            text_center(d, x + bw / 2, y + bh * 0.06, ch, int(bw * 0.58), INK)
        else:
            d.rounded_rectangle([x + 5, y, x + bw - 5, y + bh], 16, fill=(255, 255, 255, 34), outline=(255, 255, 255, 110), width=3)
    return bh

def clue_rows(im, d, y, clues, size=38, x0=70, x1=1010, gap=22):
    for i, c in enumerate(clues):
        lines = wrap(d, c, size, x1 - x0 - 150)
        h = 36 + len(lines) * int(size * 1.32)
        d.rounded_rectangle([x0, y, x1, y + h], 26, fill=(255, 255, 255, 26))
        d.rounded_rectangle([x0 + 22, y + h / 2 - 30, x0 + 82, y + h / 2 + 30], 18, fill=TQ)
        text_center(d, x0 + 52, y + h / 2 - 25, str(i + 1), 36, (255, 255, 255))
        for j, l in enumerate(lines):
            d.text((x0 + 112, y + 18 + j * int(size * 1.32)), l, font=font(size, False), fill=(255, 255, 255))
        y += h + gap
    return y

def hard(c):
    h = 1350; im = base(h); d = ImageDraw.Draw(im, 'RGBA')
    badge(d, W / 2, 56, f"GÜNÜN SORUSU · {c['no']}", size=32, h=60)
    text_center(d, W / 2, 140, c.get('headline', 'Sadece bilenler!'), 78, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
    difficulty(d, W / 2, 250)
    shadowed(im, mystery(c['plate'], 940, 300), 70, 310, 30); d = ImageDraw.Draw(im, 'RGBA')
    badge(d, W / 2, 580, c['title'], fill=(255, 255, 255), tcol=INK, size=30, h=56)
    y = clue_rows(im, d, 660, c['clues'], size=33, gap=14)
    y += 10
    bh = tiles(d, W / 2, y, c['answer'], hmax=86)
    text_center(d, W / 2, y + bh + 14, f"{c.get('hint', str(len(c['answer'].replace(' ', ''))) + ' harf')} · Cevabı yorumlara yaz", 32, GOLD2)
    brand(im, d, h - 92, small=True)
    return im

def hardstory(c):
    im = base(1920); d = ImageDraw.Draw(im, 'RGBA')
    badge(d, W / 2, 150, 'STORY SORUSU', size=34)
    text_center(d, W / 2, 250, c.get('headline', 'Bunu bilen çıkar mı?'), 74, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
    difficulty(d, W / 2, 370)
    shadowed(im, mystery(c['plate'], 940, 420), 70, 450, 34); d = ImageDraw.Draw(im, 'RGBA')
    badge(d, W / 2, 840, c['title'], fill=(255, 255, 255), tcol=INK, size=32, h=60)
    y = clue_rows(im, d, 940, c['clues'], size=38)
    y += 20
    bh = tiles(d, W / 2, y, c['answer'], hmax=104)
    text_center(d, W / 2, y + bh + 22, c.get('hint', f"{len(c['answer'].replace(' ', ''))} harf"), 38, GOLD2)
    d.rounded_rectangle([110, 1620, 970, 1730], 55, fill=GOLD)
    cta = c.get('cta', 'Cevabını BUL BAKALIM’a yorum yaz'); cs = fit(d, cta, 44, 800)
    text_center(d, W / 2, 1675 - cs * 0.68, cta, cs, INK)
    text_center(d, W / 2, 1765, c.get('note', 'Cevap yarın sabah 09:00’da'), 32, MUTED, bold=False)
    return im

def test_bar(d, y):
    """Test oyuncusu çağrısı şeridi (story'lerde bağlantı çıkartmasıyla birlikte kullanılır)."""
    d.rounded_rectangle([90, y, 990, y + 150], 40, fill=TQ)
    text_center(d, W / 2, y + 16, 'Harfingo\'yu ilk sen oyna!', 46, (255, 255, 255))
    text_center(d, W / 2, y + 82, 'Profildeki linke dokun, test oyuncusu ol', 34, (230, 255, 250), bold=False)

def answer(c):
    im = base(1920); d = ImageDraw.Draw(im, 'RGBA')
    items = c['items']; one = len(items) == 1
    badge(d, W / 2, 140, 'DÜNÜN CEVABI' if one else 'DÜNÜN CEVAPLARI', size=36, h=70)
    y = 250
    for it in items:
        ch = 470 if one else 280
        shadowed(im, city(it['plate'], 940, ch), 70, y, 34); d = ImageDraw.Draw(im, 'RGBA')
        y += ch + 40
        if it.get('label'): text_center(d, W / 2, y - 6, it['label'], 32, MUTED); y += 46
        bh = tiles(d, W / 2, y, it['word'], hmax=110 if one else 92, reveal=True); y += bh + 26
        for l in wrap(d, it['fact'], 34, 920):
            text_center(d, W / 2, y, l, 34, (255, 255, 255), bold=False); y += 46
        y += 34
    nx = c.get('next', 'Yeni soru bu akşam 21:00’de'); ns = fit(d, nx, 44, 680)
    yb = 1530 if c.get('test', True) else 1640
    d.rounded_rectangle([150, yb, 930, yb + 110], 55, fill=GOLD)
    text_center(d, W / 2, yb + 55 - ns * 0.68, nx, ns, INK)
    if c.get('test', True): test_bar(d, 1675)
    return im

def info(c):
    im = base(1920); d = ImageDraw.Draw(im, 'RGBA')
    lg = _logo().resize((300, 300), Image.LANCZOS); im.paste(lg, (W // 2 - 150, 230), lg); d = ImageDraw.Draw(im, 'RGBA')
    text_center(d, W / 2, 600, c['kicker'], 64, (255, 255, 255), stroke=5, stroke_fill=NAVY)
    ts = fit(d, c['title'], 108, 980)
    text_center(d, W / 2, 690, c['title'], ts, GOLD2, stroke=7, stroke_fill=(120, 80, 0))
    y = 900
    for i, s in enumerate(c.get('lines', [])):
        lines = wrap(d, s, 42, 700, bold=False); h = 50 + len(lines) * 56
        d.rounded_rectangle([110, y, 970, y + h], 34, fill=(255, 255, 255, 28))
        d.ellipse([145, y + h / 2 - 34, 213, y + h / 2 + 34], fill=TQ); text_center(d, 179, y + h / 2 - 30, str(i + 1), 40, (255, 255, 255))
        for j, l in enumerate(lines): d.text((250, y + 25 + j * 56), l, font=font(42, False), fill=(255, 255, 255))
        y += h + 26
    if c.get('button'):
        bs = fit(d, c['button'], 50, 640)
        d.rounded_rectangle([150, 1560, 930, 1680], 60, fill=GOLD); text_center(d, W / 2, 1590, c['button'], bs, INK)
    if c.get('note'): text_center(d, W / 2, 1720, c['note'], 34, MUTED, bold=False)
    return im

def cover2(c):
    h = 1350; im = base(h); d = ImageDraw.Draw(im, 'RGBA')
    lg = _logo().resize((200, 200), Image.LANCZOS); im.paste(lg, (W // 2 - 100, 70), lg); d = ImageDraw.Draw(im, 'RGBA')
    ts = fit(d, c['title'], 96, 960)
    text_center(d, W / 2, 300, c['title'], ts, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
    ss = fit(d, c.get('sub', ''), 64, 960)
    text_center(d, W / 2, 430, c.get('sub', ''), ss, (255, 255, 255), stroke=4, stroke_fill=NAVY)
    if c.get('pill'): badge(d, W / 2, 545, c['pill'], size=42, h=84, pad=46)
    for i, pl in enumerate(c['plates'][:6]):
        shadowed(im, city(pl, 320, 200), 45 + (i % 3) * 340, 690 + (i // 3) * 230, 24, blur=16, alpha=120)
    d = ImageDraw.Draw(im, 'RGBA'); brand(im, d, h - 100, small=True)
    return im

def _ses_yolu(path):
    return path[:-4] + '.ses.wav'


def challenge2(c, path):
    L = c['letters']; words = c['words']; dur = 13; n = dur * FPS
    found_at = [8.2 + i * 0.75 for i in range(len(words))]
    olay = [(i * 0.07, 'pop') for i in range(len(L))]
    olay += [(1.6 + k, 'tik2' if k >= 4 else 'tik') for k in range(6)] + [(7.6, 'bitti')]
    olay += [(found_at[i], 'final' if len(w) == len(L) else 'zil') for i, w in enumerate(words)]
    ses.muzik(_ses_yolu(path), dur, tohum='c2' + L, olaylar=olay)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', _ses_yolu(path), '-shortest',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-t', str(dur), path], stdin=subprocess.PIPE)
    bg0 = base(1920); d0 = ImageDraw.Draw(bg0, 'RGBA')
    badge(d0, W / 2, 120, 'ZOR SEVİYE', fill=FLAME, tcol=(255, 255, 255), size=38, h=72)
    text_center(d0, W / 2, 230, f'{len(words)} kelime saklı', 84, (255, 255, 255), stroke=5, stroke_fill=NAVY)
    text_center(d0, W / 2, 340, f'Biri {len(max(words, key=len))} harfli!', 68, GOLD2, stroke=5, stroke_fill=(120, 80, 0))
    d0.ellipse([W / 2 - 350, 860 - 350, W / 2 + 350, 860 + 350], fill=(255, 255, 255, 22))
    brand(bg0, d0, 1790, small=True)
    found_at = [8.2 + i * 0.75 for i in range(len(words))]
    for f in range(n):
        t = f / FPS; im = bg0.copy(); d = ImageDraw.Draw(im, 'RGBA')
        cx, cy, R = W / 2, 860, 255
        for i, ch in enumerate(L):
            a = -math.pi / 2 + i * 2 * math.pi / len(L); k = back(clamp((t - i * 0.07) / 0.4))
            x, y = cx + R * math.cos(a), cy + R * math.sin(a); r = 82 * k
            if r > 2:
                d.ellipse([x - r, y - r, x + r, y + r], fill=TILE); text_center(d, x, y - 54 * k, ch, max(8, int(86 * k)), INK)
        if t < 8:
            if t < 1.6: text_center(d, cx, cy - 50, 'Hazır mısın?', 52, (255, 255, 255))
            else:
                sec = max(1, 6 - int(t - 1.6)) if t < 7.6 else 0
                if sec: text_center(d, cx, cy - 95, str(min(5, sec)), 150, GOLD2 if sec > 2 else FLAME)
                else: text_center(d, cx, cy - 50, 'Süre doldu!', 56, FLAME)
            text_center(d, W / 2, 1300, 'Kaç tanesini buldun?', 58, (255, 255, 255))
            text_center(d, W / 2, 1390, 'Yorumlara yaz, sonra cevaplara bak', 38, MUTED, bold=False)
        else:
            for i, w in enumerate(words):
                k = ease(clamp((t - found_at[i]) / 0.35))
                if k > 0:
                    bw = 150 + 70 * len(w); y = 1240 + i * 104
                    col = FLAME if len(w) == len(L) else GOLD
                    d.rounded_rectangle([W / 2 - bw / 2, y, W / 2 + bw / 2, y + 88], 28, fill=col + (int(255 * k),))
                    text_center(d, W / 2, y + 8, w, 58, (INK if col == GOLD else (255, 255, 255)) + (int(255 * k),))
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.remove(_ses_yolu(path))

KINDS = {'hard': hard, 'hardstory': hardstory, 'answer': answer, 'info': info, 'cover2': cover2}

def cityguess(c, path):
    """14 sn 'Bu hangi şehir?' Reels: bulanık görsel yavaşça netleşir, 3 ipucu sırayla gelir, sonda cevap.
    {"kind":"cityguess","plate":36,"answer":"KARS","clues":["...","...","..."]}"""
    dur = 14; n = dur * FPS; plate = c['plate']; ans = c['answer']; clues = c['clues']
    olay = [(0.6 + k, 'tik2' if k >= 7 else 'tik') for k in range(10)]
    olay += [(t, 'whoosh') for t in (1.0, 4.2, 7.4)] + [(10.6, 'final')]
    ses.muzik(_ses_yolu(path), dur, tohum='cg' + ans, olaylar=olay)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', _ses_yolu(path), '-shortest',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-t', str(dur), path], stdin=subprocess.PIPE)
    bg0 = base(1920); d0 = ImageDraw.Draw(bg0, 'RGBA')
    badge(d0, W / 2, 110, 'ŞEHRİ BİL', fill=FLAME, tcol=(255, 255, 255), size=38, h=72)
    text_center(d0, W / 2, 215, 'Bu hangi şehir?', 92, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
    text_center(d0, W / 2, 340, '3 ipucu · kaçıncıda bildin?', 44, (255, 255, 255))
    brand(bg0, d0, 1800, small=True)
    full = city(plate, 960, 600).convert('RGB')
    blurs = {}
    def blurred(level):  # level 0..4
        if level not in blurs:
            if level == 0: blurs[level] = full
            else:
                s = [0, 8, 14, 24, 40][level]
                blurs[level] = full.resize((960 // s, 600 // s), Image.BILINEAR).resize((960, 600), Image.NEAREST).filter(ImageFilter.GaussianBlur(4))
        return blurs[level]
    clue_t = [1.0, 4.2, 7.4]; reveal = 10.6
    mask = Image.new('L', (960, 600), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, 960, 600], 36, fill=255)
    for f in range(n):
        t = f / FPS; im = bg0.copy()
        lvl = 4 if t < clue_t[1] else 3 if t < clue_t[2] else 2 if t < reveal else 0
        im.paste(blurred(lvl), (60, 430), mask); d = ImageDraw.Draw(im, 'RGBA')
        if t < reveal:
            left = max(0, math.ceil(reveal - t))
            d.ellipse([W / 2 - 70, 660, W / 2 + 70, 800], fill=NAVY + (200,))
            text_center(d, W / 2, 668, str(left), 90, GOLD2 if left > 3 else FLAME)
        y = 1080
        for i, cl in enumerate(clues):
            k = ease(clamp((t - clue_t[i]) / 0.4))
            if k <= 0: break
            lines = wrap(d, cl, 40, 760); h = 40 + len(lines) * 54
            a = int(255 * k); off = int((1 - k) * 30)
            d.rounded_rectangle([70, y + off, 1010, y + off + h], 28, fill=(255, 255, 255, int(30 * k)))
            d.rounded_rectangle([95, y + off + h / 2 - 32, 159, y + off + h / 2 + 32], 18, fill=TQ + (a,))
            text_center(d, 127, y + off + h / 2 - 27, str(i + 1), 38, (255, 255, 255, a))
            for j, l in enumerate(lines): d.text((190, y + off + 20 + j * 54), l, font=font(40, False), fill=(255, 255, 255, a))
            y += h + 18
        if t >= reveal:
            k = back(clamp((t - reveal) / 0.5))
            w = d.textlength(ans, font=font(110)) + 120
            d.rounded_rectangle([W / 2 - w / 2 * k, 900, W / 2 + w / 2 * k, 1050], 40, fill=GOLD)
            if k > 0.6: text_center(d, W / 2, 905, ans, 110, INK)
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.remove(_ses_yolu(path))
