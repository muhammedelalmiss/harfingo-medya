"""BUL BAKALIM — cevabı göstermeyen, yorum yazdıran sesli Reels serisi.

Her bölüm ~10-11 sn, dikey 1080x1920, telifsiz sentez müzik + senkron efektler (ses.py).
Akış:  [önceki bölümün cevabı, 1.4 sn — "dun" verilmişse]  →  bulmaca (7 sn, son 5 sn geri sayım,
       son 3 sn kalp atışı)  →  donmuş bulmaca + çağrı: "Cevabını yorumlara yaz 👇 · Doğru bilene ✅ atıyoruz ·
       Cevap bir sonraki bölümde". CEVAP ASLA GÖSTERİLMEZ; bir sonraki bölümün başında ("dun") açıklanır.
Sunucu (sunucu/tools/ig_oto.py) açıklamanın ilk satırındaki "🎯 BUL BAKALIM #N" etiketinden bölümü tanır, cevabı ve
ipucunu gun.json'daki bu kayıttan okur ve yorumlara otomatik cevap verir (doğruya ✅, yanlışa ipucu; cevabı söylemez).

gun.json kaydı (ortak alanlar):  "kind", "no" (bölüm no), "answer" (cevap, BÜYÜK harf), "hint" (ör. "Bir meyve · 7 harf"),
                                 "dun": {"no": 11, "answer": "KARS"}  (isteğe bağlı: önceki bölümün cevabı)
Türler:
  bb_harf  : karışık harfler yer değiştirir, kutular boş.          {"letters": "AKRİMES"}  (cevabın harfleri, karışık)
  bb_emoji : 3 emoji sırayla belirir (şehir/kelime/deyim).          {"emojis": ["🍑", "🏔️", "♨️"]}
  bb_eksik : deyim/atasözü; bazı harfler açılır, gerisi eksik kalır. {"acik": [0, 3, 7, ...]}  (açılacak harf sıraları)
  bb_sehir : şehir fotoğrafına aşırı yakından başlar, uzaklaşır ama tam açılmaz; 2 ipucu. {"plate": 61, "clues": ["..", ".."]}
"""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import ses
from common import *
from v2 import base, badge, brand, wrap, NAVY, FLAME, _ses_yolu

EMOJI_FONT = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
_emoji_cache = {}
BASLIK = {'bb_harf': 'Harfleri diz!', 'bb_emoji': 'Emojilerden bul!', 'bb_eksik': 'Deyimi tamamla!', 'bb_sehir': 'Hangi il?'}
BULMACA = 7.0     # bulmaca süresi (sn)
CAGRI = 2.6       # son çağrı ekranı (sn)
GIRIS = 1.4       # önceki bölüm cevabı (sn)


def emoji(ch, size):
    k = (ch, size)
    if k not in _emoji_cache:
        try:
            f = ImageFont.truetype(EMOJI_FONT, 109)
            im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor='mm')
            bb = im.getbbox() or (0, 0, 160, 160)
            im = im.crop(bb); s = size / max(im.size)
            _emoji_cache[k] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        except OSError:
            _emoji_cache[k] = None
    return _emoji_cache[k]


def kutular(d, cx, y, cevap, acik=(), maxw=960, hmax=112, k=1.0):
    """Cevap uzunluğunda kutular; 'acik' sıralarındaki harfler görünür, diğerleri boş."""
    kelimeler = cevap.split(' ')
    satirlar, cur = [], ''
    for w in kelimeler:  # uzun ifadeleri satırlara böl
        t = (cur + ' ' + w).strip()
        if len(t) <= 11 or not cur: cur = t
        else: satirlar.append(cur); cur = w
    satirlar.append(cur)
    bw = min(hmax, maxw / max(len(s) for s in satirlar)); bh = min(hmax, bw * 1.15)
    idx = 0; yy = y
    for s in satirlar:
        x0 = cx - len(s) * bw / 2
        for i, ch in enumerate(s):
            gi = idx + i
            if ch != ' ':
                x = x0 + i * bw
                if gi in acik:
                    d.rounded_rectangle([x + 5, yy, x + bw - 5, yy + bh], 16, fill=TILE + (int(255 * k),))
                    text_center(d, x + bw / 2, yy + bh * 0.06, ch, int(bw * 0.58), INK + (int(255 * k),))
                else:
                    d.rounded_rectangle([x + 5, yy, x + bw - 5, yy + bh], 16, fill=(255, 255, 255, int(34 * k)),
                                        outline=(255, 255, 255, int(120 * k)), width=3)
        idx += len(s) + 1; yy += bh + 18
    return yy


def _sira(cevap):
    """Kutu sıra numaraları cevabın karakter sıralarıyla aynı (boşluklar dahil)."""
    return cevap


def render(c, path):
    tur = c['kind']; no = c['no']; cevap = c['answer']; ipucu = c.get('hint', '')
    dun = c.get('dun'); g0 = GIRIS if dun else 0.0
    if tur == 'bb_harf' and sorted(c['letters'].replace(' ', '')) != sorted(cevap.replace(' ', '')):
        raise ValueError(f'bb_harf #{no}: letters ({c["letters"]}) cevabın ({cevap}) harfleriyle aynı değil')
    if tur == 'bb_eksik' and any(not (0 <= i < len(cevap)) or cevap[i] == ' ' for i in c.get('acik', [])):
        raise ValueError(f'bb_eksik #{no}: acik sıraları boşluğa ya da cevap dışına denk geliyor')
    if tur == 'bb_eksik' and len(c.get('acik', [])) > len(cevap.replace(' ', '')) * 0.5:
        raise ValueError(f'bb_eksik #{no}: harflerin yarısından fazlası açılıyor, çok kolay')
    b0, b1 = g0, g0 + BULMACA; dur = round(b1 + CAGRI, 2); n = int(dur * FPS)
    # ---- ses ----
    olay = [(b0 + 0.05, 'whoosh')]
    if dun: olay.append((0.25, 'zil'))
    if tur == 'bb_harf': olay += [(b0 + 0.3 + i * 0.06, 'pop') for i in range(len(c['letters']))] + [(b0 + t, 'swap') for t in (1.0, 1.6, 2.2)]
    if tur == 'bb_emoji': olay += [(b0 + t, 'pop') for t in (0.4, 1.2, 2.0)]
    if tur == 'bb_eksik':
        ac = c.get('acik', []); olay += [(b0 + 0.6 + i * (3.6 / max(1, len(ac))), 'flip') for i in range(len(ac))]
    if tur == 'bb_sehir': olay += [(b0 + 2.4, 'whoosh'), (b0 + 4.4, 'whoosh')]
    olay += [(b1 - 5 + k, 'tik2' if k >= 3 else 'tik') for k in range(5)] + [(b1 - 3 + k, 'kalp') for k in range(3)] + [(b1, 'bitti')]
    ses.muzik(_ses_yolu(path), dur, tohum=f'bb{no}{cevap}', olaylar=olay, muzik_seviye=0.36)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', _ses_yolu(path), '-shortest', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '160k', '-t', str(dur), path], stdin=subprocess.PIPE)
    # ---- sabit katman ----
    bg0 = base(1920); d0 = ImageDraw.Draw(bg0, 'RGBA')
    badge(d0, W / 2, 110, f'BUL BAKALIM #{no}', fill=FLAME, tcol=(255, 255, 255), size=38, h=72)
    text_center(d0, W / 2, 210, BASLIK[tur], 92, GOLD2, stroke=6, stroke_fill=(120, 80, 0))
    brand(bg0, d0, 1800, small=True)
    # bb_sehir için fotoğraf
    foto = None
    if tur == 'bb_sehir':
        foto = city(c['plate'], 1920, 1200).convert('RGB')
        odak = c.get('odak', [0.5, 0.5])
    maske = Image.new('L', (960, 500), 0); ImageDraw.Draw(maske).rounded_rectangle([0, 0, 960, 500], 36, fill=255)
    karisik = list(c.get('letters', ''))
    swaps = [(1.0, 0, len(karisik) - 1), (1.6, 1, len(karisik) - 2), (2.2, 2, len(karisik) - 3)]

    for f in range(n):
        t = f / FPS; im = bg0.copy(); d = ImageDraw.Draw(im, 'RGBA')
        if dun and t < g0:  # önceki bölümün cevabı
            k = back(clamp(t / 0.35)); a = int(255 * min(1, (g0 - t) / 0.25)) if t > g0 - 0.25 else 255
            text_center(d, W / 2, 600, f'#{dun["no"]} cevabı', 56, (255, 255, 255, a))
            fs = 104
            while d.textlength(dun['answer'], font=font(fs)) > 880 and fs > 40: fs -= 4
            w = d.textlength(dun['answer'], font=font(fs)) + 120
            d.rounded_rectangle([W / 2 - w / 2 * k, 720, W / 2 + w / 2 * k, 870], 40, fill=GOLD + (a,))
            if k > 0.6: text_center(d, W / 2, 795 - fs * 0.66, dun['answer'], fs, INK + (a,))
            text_center(d, W / 2, 930, 'Bildin mi? Yorumuna bak, cevap yazdık!', 40, MUTED + (a,), bold=False)
            p.stdin.write(im.convert('RGB').tobytes()); continue
        u = min(t - b0, BULMACA)  # bulmaca zamanı (çağrıda donar)
        # ---- bulmaca ----
        if tur == 'bb_harf':
            harfler = karisik[:]
            for ts, i, j in swaps:
                if u >= ts + 0.3 and 0 <= i < j < len(harfler): harfler[i], harfler[j] = harfler[j], harfler[i]
            m = len(harfler); bw = min(128, 960 / m); y = 560
            for i, ch in enumerate(harfler):
                k = back(clamp((u - 0.3 - i * 0.06) / 0.35))
                x = W / 2 - m * bw / 2 + i * bw
                for ts, a1, a2 in swaps:  # yer değiştirme animasyonu
                    if ts <= u < ts + 0.3 and i in (a1, a2):
                        q = ease((u - ts) / 0.3); hedef = a2 if i == a1 else a1
                        x = x + (hedef - i) * bw * q; y_off = -60 * math.sin(math.pi * q)
                        break
                else:
                    y_off = 0
                if k > 0.05:
                    s = (bw - 12) * k
                    d.rounded_rectangle([x + bw / 2 - s / 2, y + y_off + 60 - s / 2, x + bw / 2 + s / 2, y + y_off + 60 + s / 2], 20, fill=TILE)
                    text_center(d, x + bw / 2, y + y_off + 60 - s * 0.42, ch, max(8, int(s * 0.62)), INK)
            kutular(d, W / 2, 820, cevap, k=ease(clamp((u - 0.8) / 0.4)))
        elif tur == 'bb_emoji':
            em = c['emojis'][:3]
            for i, ch in enumerate(em):
                k = back(clamp((u - 0.4 - i * 0.8) / 0.4))
                if k <= 0.02: continue
                e = emoji(ch, int(230 * k))
                cx = W / 2 + (i - (len(em) - 1) / 2) * 300
                if e is not None: im.alpha_composite(e, (int(cx - e.width / 2), int(700 - e.height / 2))) if im.mode == 'RGBA' else im.paste(e, (int(cx - e.width / 2), int(700 - e.height / 2)), e)
                else: text_center(d, cx, 600, ch, 160, (255, 255, 255))
                if i < len(em) - 1 and k > 0.9: text_center(d, cx + 150, 650, '+', 70, MUTED)
            kutular(d, W / 2, 920, cevap, k=ease(clamp((u - 2.6) / 0.4)))
        elif tur == 'bb_eksik':
            ac = c.get('acik', []); adim = 3.6 / max(1, len(ac))
            gorunen = {ac[i] for i in range(len(ac)) if u >= 0.6 + i * adim}
            kutular(d, W / 2, 560, cevap, acik=gorunen, hmax=96, k=ease(clamp(u / 0.4)))
        elif tur == 'bb_sehir':
            z = 6.0 - 3.6 * ease(clamp(u / BULMACA))  # 6x → 2.4x, asla tam açılmaz
            cw, ch_ = 1920 / z, 1000 / z
            ox = clamp(odak[0] * 1920 - cw / 2, 0, 1920 - cw); oy = clamp(odak[1] * 1200 - ch_ / 2, 0, 1200 - ch_)
            kes = foto.crop((int(ox), int(oy), int(ox + cw), int(oy + ch_))).resize((960, 500), Image.BILINEAR)
            if u < 2.4: kes = kes.filter(ImageFilter.GaussianBlur(6 - 2.5 * u))
            im.paste(kes, (60, 480), maske); d = ImageDraw.Draw(im, 'RGBA')
            y = 1010
            for i, cl in enumerate(c.get('clues', [])[:2]):
                k = ease(clamp((u - 2.4 - i * 2.0) / 0.4))
                if k <= 0: break
                lines = wrap(d, cl, 40, 760); h = 40 + len(lines) * 54; a = int(255 * k)
                d.rounded_rectangle([70, y, 1010, y + h], 28, fill=(255, 255, 255, int(30 * k)))
                d.rounded_rectangle([95, y + h / 2 - 32, 159, y + h / 2 + 32], 18, fill=TQ + (a,))
                text_center(d, 127, y + h / 2 - 27, str(i + 1), 38, (255, 255, 255, a))
                for j, l in enumerate(lines): d.text((190, y + 20 + j * 54), l, font=font(40, False), fill=(255, 255, 255, a))
                y += h + 18
        # ipucu hapı
        if ipucu and tur != 'bb_sehir':
            k = ease(clamp((u - 1.0) / 0.4))
            if k > 0:
                w = d.textlength(ipucu, font=font(40, False)) + 70
                d.rounded_rectangle([W / 2 - w / 2, 1240, W / 2 + w / 2, 1310], 35, fill=(255, 255, 255, int(28 * k)))
                text_center(d, W / 2, 1251, ipucu, 40, (255, 255, 255, int(255 * k)), bold=False)
        # geri sayım (son 5 sn)
        kalan = b1 - t
        if 0 < kalan <= 5:
            sn = math.ceil(kalan); cx, cy = W / 2, 400
            d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], fill=NAVY + (220,))
            d.arc([cx - 52, cy - 52, cx + 52, cy + 52], -90, -90 + 360 * (kalan / 5), fill=FLAME if sn <= 2 else GOLD2, width=9)
            text_center(d, cx, cy - 42, str(sn), 64, FLAME if sn <= 2 else (255, 255, 255))
        # çağrı
        if t >= b1:
            k = back(clamp((t - b1) / 0.4))
            d.rounded_rectangle([60, 1380, 1020, 1380 + 300 * k], 40, fill=FLAME + (235,))
            if k > 0.7:
                text_center(d, W / 2, 1405, 'Cevabını yorumlara yaz', 60, (255, 255, 255))
                e = emoji('👇', 70)
                if e is not None: im.paste(e, (int(W / 2 - 35), 1490), e)
                text_center(d, W / 2, 1580, f'Doğru bilene cevap yazıyoruz · çözüm #{no + 1}. bölümde', 36, (255, 255, 255), bold=False)
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.remove(_ses_yolu(path))


KINDS = {k: render for k in BASLIK}
