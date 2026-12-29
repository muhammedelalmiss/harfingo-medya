"""Harfingo Instagram günlük içerik kiti.
Kullanım: python3 make_day.py gun.json CIKTI_KLASORU [anahtar1,anahtar2]
Yeni (v2, tercih edilen) türler için tools/v2.py başlığına bak: hard, hardstory, answer, info, cover2, challenge2.
Cevapsız Reels serisi "BUL BAKALIM" için tools/seri.py: bb_harf, bb_emoji, bb_eksik, bb_sehir.
gun.json örneği:
{
 "post1": {"kind": "cover", "title": "Haftanın şehri", "sub": "Mardin", "plates": [47, 21, 63, 27, 56, 72], "pill": "Çok yakında!"},
 "post2": {"kind": "question", "no": 2, "plate": 50, "lines": ["Kapadokya'da balonların", "üstünden geçtiği kayalar:"], "answer": "BACALARI", "reveal": 1},
 "story1": {"kind": "squestion", "plate": 61, "lines": ["Trabzon'un ünlü", "yayla gölü:"], "blank": "Uzun _ _ _"},
 "story2": {"kind": "text", "top": "Dünün cevabı", "big": "GALATA", "bullets": ["Bilenler: yorumlarda", "Bugünün sorusu 09:00'da"], "button": "Takipte kal"},
 "reel": {"kind": "challenge", "letters": "LGAASTA", "words": ["GALATA", "SALATA", "ATLAS"], "plate": 34}
}
"""
import json, sys, os, math, subprocess
from common import *
LOGO = Image.open(LOGO_PATH).convert('RGBA')

def bg(h):
    return background().crop((0, (1920 - h) // 2, 1080, (1920 - h) // 2 + h)).copy()
def logo_at(im, cx, cy, size):
    lg = LOGO.resize((size, size), Image.LANCZOS); im.paste(lg, (int(cx - size / 2), int(cy - size / 2)), lg)
def rounded(im, c, x, y, r=28):
    m = Image.new('L', c.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, c.size[0], c.size[1]], r, fill=255); im.paste(c, (x, y), m)
def footer(d, h):
    text_center(d, W / 2, h - 90, '@harfingo · Çok yakında Google Play & App Store', 30, MUTED, bold=False)

def cover(c):
    im = bg(1350); d = ImageDraw.Draw(im, 'RGBA')
    for i, pl in enumerate(c['plates'][:6]):
        rounded(im, city(pl, 330, 200), 30 + (i % 3) * 345, 800 + (i // 3) * 215, 22)
    d = ImageDraw.Draw(im, 'RGBA'); logo_at(im, W / 2, 200, 220)
    ts = 96
    while d.textlength(c['title'], font=font(ts)) > 960 and ts > 50: ts -= 4
    text_center(d, W / 2, 330 + (96 - ts) / 2, c['title'], ts, GOLD2, stroke=6, stroke_fill=(138, 93, 0))
    text_center(d, W / 2, 480, c.get('sub', ''), 70, (255, 255, 255), stroke=4, stroke_fill=DEEP)
    if c.get('pill'): pill(d, W / 2 - 260, 640, 520, 90, GOLD, c['pill'], INK, 46)
    footer(d, 1350); return im

def question(c):
    im = bg(1350); d = ImageDraw.Draw(im, 'RGBA')
    text_center(d, W / 2, 110, 'GÜNÜN SORUSU', 96, GOLD2, stroke=6, stroke_fill=(138, 93, 0))
    text_center(d, W / 2, 250, f"Soru {c['no']}", 44, (255, 255, 255), bold=False)
    rounded(im, city(c['plate'], 960, 420), 60, 340, 34); d = ImageDraw.Draw(im, 'RGBA')
    for i, l in enumerate(c['lines']): text_center(d, W / 2, 800 + i * 70, l, 54, (255, 255, 255))
    n = len(c['answer']); bw = min(125, 960 // n)
    for i in range(n):
        x = W / 2 - n * bw / 2 + i * bw
        d.rounded_rectangle([x + 6, 970, x + bw - 6, 1090], 18, fill=TILE if i < c.get('reveal', 1) else (255, 255, 255, 45))
        if i < c.get('reveal', 1): text_center(d, x + bw / 2, 982, c['answer'][i], 68, INK)
    text_center(d, W / 2, 1140, 'Cevabını yorumlara yaz!', 46, GOLD2)
    footer(d, 1350); return im

def squestion(c):
    im = background().copy(); d = ImageDraw.Draw(im, 'RGBA')
    text_center(d, W / 2, 200, 'GÜNÜN SORUSU', 104, GOLD2, stroke=6, stroke_fill=(138, 93, 0))
    rounded(im, city(c['plate'], 920, 560), 80, 400, 36); d = ImageDraw.Draw(im, 'RGBA')
    for i, l in enumerate(c['lines']): text_center(d, W / 2, 1020 + i * 75, l, 56, (255, 255, 255))
    text_center(d, W / 2, 1200, c['blank'], 80, GOLD2)
    d.rounded_rectangle([140, 1360, 940, 1560], 36, outline=(255, 255, 255, 120), width=4)
    text_center(d, W / 2, 1425, 'Cevabını DM’den yaz', 50, (255, 255, 255))
    text_center(d, W / 2, 1720, c.get('note', 'Doğru cevap akşam 20:00’de'), 36, MUTED, bold=False)
    return im

def text(c):
    im = background().copy(); d = ImageDraw.Draw(im, 'RGBA')
    logo_at(im, W / 2, 380, 260)
    text_center(d, W / 2, 580, c['top'], 76, (255, 255, 255), stroke=5, stroke_fill=DEEP)
    text_center(d, W / 2, 680, c['big'], 96, GOLD2, stroke=6, stroke_fill=(138, 93, 0))
    for i, s in enumerate(c.get('bullets', [])):
        y = 900 + i * 130
        d.rounded_rectangle([140, y, 940, y + 104], 30, fill=(255, 255, 255, 30))
        d.ellipse([170, y + 27, 220, y + 77], fill=TQ); text_center(d, 195, y + 28, str(i + 1), 34, (255, 255, 255))
        d.text((250, y + 26), s, font=font(40, False), fill=(255, 255, 255))
    if c.get('button'): pill(d, W / 2 - 330, 1420, 660, 110, GOLD, c['button'], INK, 50)
    return im

def challenge(c, path):
    """12 sn dikey Reels: harfler, 'kaç kelime bulursun?', 5 sn geri sayım, cevaplar."""
    L = c['letters']; words = c['words']; dur = 12; n = dur * FPS
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-f', 'lavfi', '-i', 'sine=frequency=880:duration=0.08,apad', '-shortest',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-t', str(dur), path], stdin=subprocess.PIPE)
    base = background()
    for f in range(n):
        t = f / FPS; im = base.copy(); d = ImageDraw.Draw(im, 'RGBA')
        text_center(d, W / 2, 170, 'Bu harflerden', 80, (255, 255, 255), stroke=5, stroke_fill=DEEP)
        text_center(d, W / 2, 270, f'{len(words)} kelime bulabilir misin?', 70, GOLD2, stroke=5, stroke_fill=(138, 93, 0))
        cx, cy, R = W / 2, 820, 260
        d.ellipse([cx - 340, cy - 340, cx + 340, cy + 340], fill=(255, 255, 255, 30))
        for i, ch in enumerate(L):
            a = -math.pi / 2 + i * 2 * math.pi / len(L); k = back(clamp((t - i * 0.08) / 0.4))
            x, y = cx + R * math.cos(a), cy + R * math.sin(a); r = 80 * k
            if r > 2:
                d.ellipse([x - r, y - r, x + r, y + r], fill=(10, 31, 68, 240)); text_center(d, x, y - 52 * k, ch, max(8, int(84 * k)), (255, 255, 255))
        if t < 6.5:
            sec = max(0, 6 - int(t - 0.5)) if t > 0.5 else 6
            text_center(d, W / 2, 1260, str(min(5, sec)) if t > 1.5 else 'Hazır mısın?', 120 if t > 1.5 else 70, (255, 255, 255))
        else:
            for i, w in enumerate(words):
                k = ease(clamp((t - 6.5 - i * 0.6) / 0.4))
                if k > 0:
                    y = 1200 + i * 130
                    d.rounded_rectangle([W / 2 - 300, y, W / 2 + 300, y + 110], 30, fill=GOLD + (int(255 * k),))
                    text_center(d, W / 2, y + 14, w, 66, INK + (int(255 * k),))
        text_center(d, W / 2, 1780, '@harfingo · Çok yakında', 34, MUTED, bold=False)
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1], encoding='utf-8')); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    import v2, seri
    fn = {'cover': cover, 'question': question, 'squestion': squestion, 'text': text, **v2.KINDS}
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    for key, c in spec.items():
        if only and key not in only: continue
        if c['kind'] == 'il_yarisi': print('atlandı: 81 İl Yarışı ayrı üretilir → tools/il_yarisi/BENIOKU.md'); continue
        if c['kind'] == 'challenge': challenge(c, os.path.join(out, key + '.mp4'))
        elif c['kind'] == 'challenge2': v2.challenge2(c, os.path.join(out, key + '.mp4'))
        elif c['kind'] == 'cityguess': v2.cityguess(c, os.path.join(out, key + '.mp4'))
        elif c['kind'] in seri.KINDS: seri.render(c, os.path.join(out, key + '.mp4'))
        else: fn[c['kind']](c).convert('RGB').save(os.path.join(out, key + '.jpg'), quality=93)
        if c['kind'] in ('challenge', 'challenge2', 'cityguess') or c['kind'] in seri.KINDS:  # Reels asla sessiz çıkmaz
            import re
            r = subprocess.run(['ffmpeg', '-v', 'info', '-i', os.path.join(out, key + '.mp4'), '-af', 'volumedetect', '-f', 'null', '-'],
                               capture_output=True, text=True).stderr
            m = re.search(r'max_volume: (-?[\d.]+) dB', r)
            if not m or float(m.group(1)) < -20:
                raise SystemExit(f'HATA: {key}.mp4 sessiz/çok kısık ({m and m.group(1)} dB) — Reels sesli olmalı')
        print('hazır', key)
