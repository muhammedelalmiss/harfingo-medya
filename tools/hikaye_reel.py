"""Harfo'nun 81 İl Yolculuğu — seslendirmeli hikâye Reels'i (1080x1920, 30 fps).

Girdi: bolum.json  {"no": 1, "plaka": 5, "harf_sayisi": 6, "ses": "<klasör: NN.wav + bilgi.json>",
                    "sahneler": ["gece", "uyan", "not", "sehir_alt", "sehir_ust", "elma", "soru", "cagri"],
                    "not_metni": "...", "sezon": "? ? ? ? ? ?"}
Her seslendirme satırı bir sahneye denk gelir (aynı sırada). Altyazı ekrana yakılır (çoğu kişi sessiz izler).
Ses: satırlar arasında kısa boşluk + tools/ses.py telifsiz müzik (alçak) + efektler.
Çalıştır:  CITIES=... LOGO=... python3 tools/hikaye_reel.py bolum.json cikti.mp4 [--kare 1.0,5.0]
"""
import json, math, os, random, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFilter
import ses
from common import *
from v2 import base, _logo, NAVY, FLAME

BOSLUK = 0.35
SON = 1.6
GECE1, GECE2 = (8, 14, 38), (24, 34, 78)


@functools.lru_cache(None)
def gece():
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(GECE1[i] + (GECE2[i] - GECE1[i]) * t) for i in range(3)))
    r = random.Random(7)
    for _ in range(140):
        x, y, s = r.randrange(W), r.randrange(int(H * 0.7)), r.choice([1, 1, 2, 2, 3])
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255))
    d.ellipse([760, 170, 940, 350], fill=(250, 240, 200))
    d.ellipse([720, 150, 900, 330], fill=GECE1)   # hilal
    return im


@functools.lru_cache(None)
def sehir(plaka):
    im = Image.open(os.path.join(CITIES, f'{plaka}.webp')).convert('RGB')
    return im


def karo(d, cx, cy, s, h, a=255, aci=0):
    d.rounded_rectangle([cx - s / 2, cy - s / 2 + 6, cx + s / 2, cy + s / 2 + 6], 18, fill=(150, 110, 40, a))
    d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], 18, fill=TILE + (a,))
    f = font(int(s * 0.6)); w = d.textlength(h, font=f)
    d.text((cx - w / 2, cy - s * 0.42), h, font=f, fill=INK + (a,))


def sar(metin, size, genislik):
    f = font(size); sat, cur = [], ''
    for k in metin.split():
        t = (cur + ' ' + k).strip()
        if ImageDraw.Draw(Image.new('L', (1, 1))).textlength(t, font=f) <= genislik:
            cur = t
        else:
            sat.append(cur); cur = k
    if cur:
        sat.append(cur)
    return sat


def altyazi(im, metin, u, y0=1260):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    size = 58
    sat = sar(metin, size, 900)
    while len(sat) > 4 and size > 42:
        size -= 4; sat = sar(metin, size, 900)
    k = ease(clamp(u / 0.25)); a = int(255 * k)
    h = len(sat) * size * 1.25 + 50
    d.rounded_rectangle([60, y0 - 25, W - 60, y0 - 25 + h], 36, fill=(5, 10, 30, int(170 * k)))
    for i, s in enumerate(sat):
        text_center(d, W / 2, y0 + i * size * 1.25, s, size, (255, 255, 255, a), stroke=3, stroke_fill=(0, 0, 0, a))
    im.paste(L, (0, 0), L)


def ust_bant(im, no):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    t = f"HARFO'NUN 81 İL YOLCULUĞU · BÖLÜM {no}"
    w = d.textlength(t, font=font(34)) + 70
    d.rounded_rectangle([(W - w) / 2, 120, (W + w) / 2, 190], 35, fill=(214, 54, 48, 235))
    text_center(d, W / 2, 132, t, 34, (255, 255, 255))
    im.paste(L, (0, 0), L)


def harfo(im, cx, cy, s, aci=0.0):
    lg = _logo().resize((int(s), int(s)))
    if aci:
        lg = lg.rotate(aci, resample=Image.BICUBIC, expand=False)
    im.paste(lg, (int(cx - s / 2), int(cy - s / 2)), lg)


def sahne_gece(u, b):
    im = gece().copy(); d = ImageDraw.Draw(im, 'RGBA')
    r = random.Random(3)
    harfler = 'ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ'
    for i, h in enumerate(harfler):
        x0 = 80 + (i * 137) % 920; y0 = 760 + (i * 89) % 360
        t = clamp((u - i * 0.04) / 2.2)
        y = y0 - t * (700 + r.random() * 300); x = x0 + math.sin(i + u * 2) * 40 * t
        a = int(255 * (1 - t))
        if a > 5:
            karo(d, x, y, 92, h, a)
    return im


def sahne_uyan(u, b):
    im = gece().copy()
    k = back(clamp(u / 0.6)); s = 330 * k
    if s > 4:
        harfo(im, W / 2, 760 + math.sin(u * 3) * 10, s, aci=math.sin(u * 4) * 6 * (1 - clamp(u / 1.5)))
    d = ImageDraw.Draw(im, 'RGBA')
    k2 = ease(clamp((u - 1.2) / 0.5))
    if k2 > 0:   # yerde duran not
        x, y = W / 2 + 180, 1010
        d.rounded_rectangle([x - 90 * k2, y - 60 * k2, x + 90 * k2, y + 60 * k2], 10, fill=(250, 240, 214, 255))
        for j in range(3):
            d.line([(x - 60 * k2, y - 25 * k2 + j * 25 * k2), (x + 60 * k2, y - 25 * k2 + j * 25 * k2)], fill=(150, 130, 100, 255), width=4)
    return im


def sahne_not(u, b):
    im = gece().copy(); d = ImageDraw.Draw(im, 'RGBA')
    k = back(clamp(u / 0.5))
    w, h = 880 * k, 620 * k
    if w > 20:
        d.rounded_rectangle([W / 2 - w / 2, 560 - h / 2, W / 2 + w / 2, 560 + h / 2], 24, fill=(250, 240, 214, 255))
    if k > 0.95:
        text_center(d, W / 2, 330, 'NOT', 54, (140, 90, 40))
        sat = sar(b.get('not_metni', ''), 60, 760)
        n = int(len(b.get('not_metni', '')) * clamp((u - 0.4) / 2.0))   # yazılıyormuş gibi
        yazi = b.get('not_metni', '')[:n]; i = 0
        for s in sat:
            parca = yazi[i:i + len(s)]; i += len(s) + 1
            if parca:
                d.text((W / 2 - 380, 430 + sat.index(s) * 80), parca, font=font(60), fill=(60, 40, 20))
        harfo(im, W / 2 + 330, 820, 150)
    return im


def _yakin(plaka, kutu, u, sure):
    """Şehir çiziminin bir bölgesine yavaşça yakınlaşır. kutu: (x0, y0, x1, y1) 0..1."""
    s = sehir(plaka); sw, sh = s.size
    z = 1 + 0.12 * clamp(u / max(sure, 0.1))
    x0, y0, x1, y1 = kutu
    cx, cy = (x0 + x1) / 2 * sw, (y0 + y1) / 2 * sh
    bw, bh = (x1 - x0) * sw / z, (y1 - y0) * sh / z
    parca = s.crop((int(cx - bw / 2), int(cy - bh / 2), int(cx + bw / 2), int(cy + bh / 2)))
    im = base(1920).convert('RGB')
    pw = 960; ph = int(pw * parca.height / parca.width)
    if ph > 860:
        ph = 860; pw = int(ph * parca.width / parca.height)
    p = parca.resize((pw, ph), Image.LANCZOS)
    m = Image.new('L', (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw, ph], 40, fill=255)
    gol = Image.new('RGBA', (pw + 40, ph + 40), (0, 0, 0, 0)); ImageDraw.Draw(gol).rounded_rectangle([20, 30, pw + 20, ph + 30], 40, fill=(0, 0, 0, 140))
    gol = gol.filter(ImageFilter.GaussianBlur(14))
    x, y = (W - pw) // 2, 260 + (880 - ph) // 2
    im.paste(gol, (x - 20, y - 20), gol); im.paste(p, (x, y), m)
    return im


def sahne_sehir_alt(u, b):
    return _yakin(b['plaka'], tuple(b.get('kutu_alt', (0.3, 0.55, 0.68, 1.0))), u, b['_sure'])


def sahne_sehir_ust(u, b):
    return _yakin(b['plaka'], tuple(b.get('kutu_ust', (0.3, 0.05, 0.7, 0.52))), u, b['_sure'])


def sahne_elma(u, b):
    im = base(1920).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(5):
        k = back(clamp((u - i * 0.18) / 0.4))
        if k <= 0:
            continue
        cx, cy, r = 220 + i * 160, 700 + (i % 2) * 120, 80 * k
        d.ellipse([cx - r, cy - r, cx + r, cy + r * 0.95], fill=(206, 38, 44))
        d.ellipse([cx - r * 0.55, cy - r * 0.6, cx - r * 0.15, cy - r * 0.2], fill=(255, 140, 140, 160))
        d.line([(cx, cy - r * 0.9), (cx + 8, cy - r * 1.25)], fill=(90, 60, 20), width=8)
        d.ellipse([cx + 8, cy - r * 1.3, cx + 8 + 42 * k, cy - r * 1.05], fill=(70, 150, 60))
    return im


def sahne_soru(u, b):
    im = gece().copy(); d = ImageDraw.Draw(im, 'RGBA')
    k = back(clamp(u / 0.4))
    text_center(d, W / 2, 380, 'Harfo şimdi', 90, (255, 255, 255, int(255 * k)), stroke=5, stroke_fill=(0, 0, 0, 200))
    text_center(d, W / 2, 490, 'hangi şehirde?', 110, GOLD2 + (int(255 * k),), stroke=6, stroke_fill=(120, 80, 0, 220))
    n = int(b.get('harf_sayisi', 6)); s = min(130, 900 // n - 14); x0 = W / 2 - (n - 1) * (s + 14) / 2
    for i in range(n):
        kk = back(clamp((u - 0.3 - i * 0.08) / 0.3))
        if kk > 0.02:
            karo(d, x0 + i * (s + 14), 800, s * kk, '?')
    text_center(d, W / 2, 920, f'{n} harf', 50, MUTED)
    harfo(im, W / 2, 1110, 170 + math.sin(u * 5) * 6)
    return im


def sahne_cagri(u, b):
    im = gece().copy(); d = ImageDraw.Draw(im, 'RGBA')
    k = back(clamp(u / 0.4))
    w = 900 * k
    if w > 20:
        d.rounded_rectangle([W / 2 - w / 2, 330, W / 2 + w / 2, 470], 70, fill=FLAME + (255,))
    if k > 0.9:
        text_center(d, W / 2, 362, 'Cevabını yorumlara yaz', 60, (255, 255, 255))
    text_center(d, W / 2, 540, "Doğru bilenler sonraki bölümde", 50, (255, 255, 255))
    text_center(d, W / 2, 605, "Harfo'nun yardımcıları olarak anılacak!", 50, GOLD2)
    text_center(d, W / 2, 760, 'Sezon şifresi', 44, MUTED, bold=False)
    sz = b.get('sezon', '? ? ? ? ? ?').split()
    s = 96; x0 = W / 2 - (len(sz) - 1) * (s + 12) / 2
    for i, h in enumerate(sz):
        karo(d, x0 + i * (s + 12), 880, s, h)
    harfo(im, W / 2, 1080, 150)
    return im


CIZ = {'gece': sahne_gece, 'uyan': sahne_uyan, 'not': sahne_not, 'sehir_alt': sahne_sehir_alt, 'sehir_ust': sahne_sehir_ust,
       'elma': sahne_elma, 'soru': sahne_soru, 'cagri': sahne_cagri}


def plan(b):
    bilgi = json.load(open(os.path.join(b['ses'], 'bilgi.json'), encoding='utf-8'))['satirlar']
    t = 0.3; ak = []
    for i, s in enumerate(bilgi):
        sure = s['sure'] + BOSLUK
        if i == len(bilgi) - 1:
            sure += SON
        ak.append({'bas': t, 'sure': sure, 'ses': s['sure'], 'metin': s['metin'], 'dosya': os.path.join(b['ses'], s['dosya']),
                   'sahne': b['sahneler'][i]})
        t += sure
    return ak, t


def kare(b, ak, t):
    for i, a in enumerate(ak):
        if t < a['bas'] + a['sure'] or i == len(ak) - 1:
            u = max(0.0, t - a['bas'])
            bb = dict(b, _sure=a['sure'])
            im = CIZ[a['sahne']](u, bb)
            if u < 0.3 and i > 0:   # önceki sahneden yumuşak geçiş
                onceki = CIZ[ak[i - 1]['sahne']](ak[i - 1]['sure'], dict(b, _sure=ak[i - 1]['sure']))
                ust_bant(onceki, b['no']); altyazi(onceki, ak[i - 1]['metin'], 1)
                im = Image.blend(onceki.convert('RGB'), im.convert('RGB'), ease(u / 0.3))
            ust_bant(im, b['no'])
            if a['sahne'] not in ('soru', 'cagri') or u < a['ses']:
                altyazi(im, a['metin'], u, y0=1300 if a['sahne'] not in ('soru', 'cagri') else 1330)
            return im.convert('RGB')


def ses_kur(b, ak, toplam, yol):
    """Anlatım satırlarını zamanına yerleştirir, altına alçak müzik koyar."""
    sr = 44100
    import numpy as np
    an = np.zeros(int(toplam * sr) + sr, dtype=np.float32)
    for a in ak:
        with wave.open(a['dosya']) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
            fr = w.getframerate()
        if fr != sr:
            x = np.interp(np.arange(0, len(x), fr / sr), np.arange(len(x)), x).astype(np.float32)
        i = int(a['bas'] * sr); an[i:i + len(x)] += x[:len(an) - i] * 0.95
    olay = [(0.2, 'whoosh')] + [(a['bas'], 'flip') for a in ak[1:6]]
    soru = next((a for a in ak if a['sahne'] == 'soru'), None)
    if soru:
        olay += [(soru['bas'], 'kalp'), (soru['bas'] + 0.3, 'pop')]
    ses.muzik(yol + '.muzik.wav', toplam, tohum=f"hikaye-{b['no']}", olaylar=olay, muzik_seviye=0.22)
    with wave.open(yol + '.muzik.wav') as w:
        ch = w.getnchannels(); m = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        msr = w.getframerate()
    m = m.reshape(-1, ch).mean(axis=1) if ch > 1 else m
    if msr != sr:
        m = np.interp(np.arange(0, len(m), msr / sr), np.arange(len(m)), m).astype(np.float32)
    n = min(len(an), len(m)); mix = an[:n].copy()
    # anlatım varken müziği biraz daha kıs (ducking)
    zarf = np.convolve((np.abs(an[:n]) > 0.02).astype(np.float32), np.ones(4410) / 4410, mode='same')
    mix += m[:n] * (1 - 0.55 * np.clip(zarf * 3, 0, 1))
    mix = np.clip(mix / max(1.0, np.abs(mix).max() / 0.95), -1, 1)
    with wave.open(yol, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    os.remove(yol + '.muzik.wav')


def render(b, cikti):
    ak, toplam = plan(b)
    wav = cikti[:-4] + '.wav'
    ses_kur(b, ak, toplam, wav)
    n = int(toplam * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-shortest', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', cikti + '.tmp.mp4'], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(kare(b, ak, f / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(cikti + '.tmp.mp4', cikti); os.remove(wav)
    return cikti


if __name__ == '__main__':
    b = json.load(open(sys.argv[1], encoding='utf-8'))
    if not os.path.isabs(b['ses']):
        b['ses'] = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), b['ses'])
    if '--kare' in sys.argv:
        ak, toplam = plan(b)
        for z in sys.argv[sys.argv.index('--kare') + 1].split(','):
            kare(b, ak, float(z)).save(f'{sys.argv[2]}-{z}.jpg', quality=85)
        print('süre', round(toplam, 1))
    else:
        render(b, sys.argv[2])
