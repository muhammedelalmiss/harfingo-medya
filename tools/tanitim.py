"""Harfingo tanıtım videosu (dikey 1080x1920, ~22 sn, telifsiz sentez müzik).

Kaynak: play/ss/ekran1-6.png (başlıklı mağaza görüntüleri). Akış: logo girişi (2 sn) → 6 görüntü (her biri 2.8 sn,
hafif yakınlaşma, kayarak geçiş + whoosh) → kapanış çağrısı (3 sn).
Çalıştır:  LOGO=<logo.png> python3 tools/tanitim.py [cikti.mp4] ["kapanış alt yazısı"]
"""
import os, subprocess, sys
from PIL import Image, ImageDraw
import ses
from common import *
from v2 import base, _logo, NAVY, FLAME

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIRIS, SAHNE, GECIS, KAPANIS = 2.0, 2.8, 0.45, 3.2


def render(path, alt='Çok yakında Google Play\'de'):
    ss = [Image.open(os.path.join(KOK, 'play', 'ss', f'ekran{i}.png')).convert('RGB').resize((W, H)) for i in range(1, 7)]
    dur = GIRIS + SAHNE * len(ss) + KAPANIS; n = int(dur * FPS)
    olay = [(0.15, 'whoosh'), (0.6, 'pop')] + [(GIRIS + i * SAHNE - 0.15, 'swap') for i in range(len(ss))] + [(dur - KAPANIS, 'final')]
    ses.muzik(path[:-4] + '.wav', dur, tohum='tanitim-harfingo', olaylar=olay, muzik_seviye=0.5)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', path[:-4] + '.wav', '-shortest', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '160k', path], stdin=subprocess.PIPE)
    arka = base(1920).convert('RGB')
    logo = _logo()

    def giris(t):
        im = arka.copy(); d = ImageDraw.Draw(im, 'RGBA')
        k = back(clamp(t / 0.6)); s = int(360 * k)
        if s > 4:
            lg = logo.resize((s, s)); im.paste(lg, (W // 2 - s // 2, 640 - s // 2), lg)
        a = int(255 * clamp((t - 0.5) / 0.4))
        text_center(d, W / 2, 860, 'Harfingo', 130, GOLD2 + (a,), stroke=6, stroke_fill=(120, 80, 0, a))
        text_center(d, W / 2, 1030, 'Türkiye\'yi kelimelerle gez', 58, (255, 255, 255, a), bold=False)
        return im

    def sahne(i, u):  # u: sahne içi zaman
        z = 1.0 + 0.05 * (u / SAHNE)
        im = ss[i].resize((int(W * z), int(H * z)), Image.BILINEAR)
        ox, oy = (im.width - W) // 2, (im.height - H) // 2
        return im.crop((ox, oy, ox + W, oy + H))

    def kapanis(t):
        im = arka.copy(); d = ImageDraw.Draw(im, 'RGBA')
        k = back(clamp(t / 0.5))
        s = 260; lg = logo.resize((s, s)); im.paste(lg, (W // 2 - s // 2, 470), lg)
        text_center(d, W / 2, 760, 'Harfingo', 120, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
        text_center(d, W / 2, 910, '81 il · 600 bölüm · her gün yeni bulmaca', 46, (255, 255, 255), bold=False)
        w = (d.textlength(alt, font=font(54)) + 120) * k
        if w > 10: d.rounded_rectangle([W / 2 - w / 2, 1090, W / 2 + w / 2, 1230], 70, fill=FLAME)
        if k > 0.95: text_center(d, W / 2, 1118, alt, 54, (255, 255, 255))
        text_center(d, W / 2, 1300, '@harfingo', 50, MUTED)
        return im

    son_sahne = None
    for f in range(n):
        t = f / FPS
        if t < GIRIS:
            im = giris(t)
            kalan = GIRIS - t
            if kalan < GECIS:  # ilk görüntü aşağıdan kayarak gelir
                q = ease(1 - kalan / GECIS); s0 = sahne(0, 0)
                im.paste(s0.crop((0, 0, W, int(H * q))), (0, H - int(H * q)))
        elif t < GIRIS + SAHNE * len(ss):
            i = int((t - GIRIS) // SAHNE); u = t - GIRIS - i * SAHNE
            im = sahne(i, u); son_sahne = i
            if u > SAHNE - GECIS:  # sonraki sahne sağdan kayar
                q = ease((u - (SAHNE - GECIS)) / GECIS)
                sonraki = sahne(i + 1, 0) if i + 1 < len(ss) else kapanis(0)
                x = int(W * (1 - q)); im.paste(sonraki.crop((0, 0, W - x, H)), (x, 0))
        else:
            im = kapanis(t - GIRIS - SAHNE * len(ss))
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.remove(path[:-4] + '.wav')
    return path


if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'tanitim.mp4', *(sys.argv[2:3]))
