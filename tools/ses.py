"""Harfingo Reels sesi — tamamen burada sentezlenen, telifsiz müzik + videoyla senkron efektler.

    from ses import muzik
    muzik('x.wav', sure=13, tohum='SERAMİK', olaylar=[(0.0,'pop'), (1.6,'tik'), (7.6,'bitti'), (8.2,'zil'), ...])

Olay türleri: pop (harf/kutu çıkışı), tik (geri sayım), tik2 (son saniyeler, daha tiz), bitti (süre doldu),
whoosh (ipucu geliyor), zil (doğru kelime), final (büyük cevap), swap (harf yer değiştirme), kalp (gerilim), flip (kart çevirme). Tohum aynıysa aynı müzik çıkar; farklı
günler farklı akor/tempo/enstrüman alır, her Reels aynı şarkıyla çıkmaz.
"""
import hashlib, wave
import numpy as np

SR = 44100

# Akor yürüyüşleri (MIDI kök + tür). Hepsi neşeli/merak uyandıran, oyun havası.
YURUYUSLER = [
    [(57, 'm'), (53, 'M'), (48, 'M'), (55, 'M')],   # Am F C G
    [(48, 'M'), (55, 'M'), (57, 'm'), (53, 'M')],   # C G Am F
    [(50, 'm'), (55, 'M'), (48, 'M'), (57, 'm')],   # Dm G C Am
    [(53, 'M'), (55, 'M'), (52, 'm'), (57, 'm')],   # F G Em Am
    [(55, 'M'), (52, 'm'), (48, 'M'), (50, 'm')],   # G Em C Dm
]


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _akor(kok, tur):
    return [kok, kok + (3 if tur == 'm' else 4), kok + 7]


def _zarf(n, a=0.005, r=0.2, sus=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    return e * np.exp(-t / r) if sus is None else e


def _ekle(buf, i, x, pan=0.0):
    i = int(i)
    if i >= buf.shape[0] or i < 0:
        return
    x = x[: buf.shape[0] - i]
    buf[i:i + len(x), 0] += x * (1 - max(0, pan))
    buf[i:i + len(x), 1] += x * (1 + min(0, pan))


def _ton(f, dur, dalga='sin', r=0.25, a=0.004):
    n = int(dur * SR); t = np.arange(n) / SR
    if dalga == 'sin':
        x = np.sin(2 * np.pi * f * t)
    elif dalga == 'pluck':  # parlak, yumuşak tel
        x = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.6 * np.exp(-t * (2 + k * 1.5)) for k in range(1, 7))
    elif dalga == 'mallet':  # marimba benzeri
        x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 18)
    elif dalga == 'pad':
        x = sum(np.sin(2 * np.pi * f * (1 + d) * t) for d in (-0.004, 0, 0.005)) / 3
        x += 0.25 * np.sin(2 * np.pi * f * 2 * t)
    else:
        x = np.sin(2 * np.pi * f * t)
    return x * _zarf(n, a, r)


def _kick(g=1.0):
    n = int(0.28 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return g * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)


def _hat(rng, g=1.0):
    n = int(0.05 * SR)
    x = rng.standard_normal(n); x = np.diff(np.concatenate([[0], x]))  # tiz
    return g * x * np.exp(-np.arange(n) / SR * 90) * 0.22


def _clap(rng, g=1.0):
    n = int(0.18 * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n); x = x - np.convolve(x, np.ones(8) / 8, 'same')
    e = np.exp(-t * 22) + 0.6 * np.exp(-np.abs(t - 0.012) * 400)
    return g * x * e * 0.5


def _sfx(tur, rng):
    if tur == 'pop':
        n = int(0.09 * SR); t = np.arange(n) / SR
        f = 500 + 900 * np.exp(-t * 60)
        return 0.55 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)
    if tur in ('tik', 'tik2'):
        f = 1500 if tur == 'tik' else 2100
        return 0.45 * _ton(f, 0.06, 'sin', r=0.012, a=0.001) + 0.25 * _ton(f * 2.01, 0.06, 'sin', r=0.008, a=0.001)
    if tur == 'bitti':
        x = np.zeros(int(0.5 * SR))
        for k, m in enumerate((72, 67, 64)):
            y = _ton(_hz(m), 0.3, 'mallet', r=0.15); s = int(k * 0.09 * SR); x[s:s + len(y)] += y[: len(x) - s]
        return 0.45 * x
    if tur == 'whoosh':
        n = int(0.45 * SR); t = np.arange(n) / SR
        x = rng.standard_normal(n)
        # zamanla açılan alçak geçiren (tek kutuplu) süpürme
        a = 0.02 + 0.5 * np.sin(np.pi * t / t[-1]) ** 2
        y = np.zeros(n); acc = 0.0
        for i in range(n):
            acc += a[i] * (x[i] - acc); y[i] = acc
        return 0.5 * y * np.sin(np.pi * t / t[-1])
    if tur == 'swap':  # kısa hızlı süpürme (harfler yer değiştirirken)
        n = int(0.18 * SR); t = np.arange(n) / SR
        f = 900 + 1800 * (t / t[-1])
        return 0.22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) ** 2 + 0.08 * rng.standard_normal(n) * np.sin(np.pi * t / t[-1])
    if tur == 'kalp':  # kalp atışı: iki boğuk vuruş (gerilim)
        x = np.zeros(int(0.5 * SR))
        for s0, g in ((0.0, 1.0), (0.17, 0.7)):
            n = int(0.16 * SR); t = np.arange(n) / SR
            y = g * np.sin(2 * np.pi * (48 + 30 * np.exp(-t * 25)) * t) * np.exp(-t * 18)
            i = int(s0 * SR); x[i:i + n] += y[: len(x) - i]
        return 0.9 * x
    if tur == 'flip':  # kart çevirme tıkı
        n = int(0.05 * SR); t = np.arange(n) / SR
        return 0.35 * rng.standard_normal(n) * np.exp(-t * 120) + 0.25 * np.sin(2 * np.pi * 1200 * t) * np.exp(-t * 80)
    if tur == 'zil':
        return 0.32 * (_ton(_hz(84), 0.5, 'sin', r=0.18) + 0.5 * _ton(_hz(91), 0.5, 'sin', r=0.12))
    if tur == 'final':
        x = np.zeros(int(1.4 * SR))
        for k, m in enumerate((72, 76, 79, 84)):
            y = _ton(_hz(m), 1.0, 'mallet', r=0.35) + 0.4 * _ton(_hz(m + 12), 1.0, 'sin', r=0.2)
            s = int(k * 0.07 * SR); x[s:s + len(y)] += y[: len(x) - s]
        return 0.4 * x
    return np.zeros(1)


def muzik(yol, sure, tohum='harfingo', olaylar=(), muzik_seviye=0.42, efekt_seviye=1.0):
    h = int(hashlib.sha1(str(tohum).encode('utf-8')).hexdigest(), 16)
    rng = np.random.default_rng(h % 2 ** 32)
    prog = YURUYUSLER[h % len(YURUYUSLER)]
    bpm = [112, 118, 124, 128][(h >> 8) % 4]
    lead = ['pluck', 'mallet'][(h >> 12) % 2]
    beat = 60 / bpm; bar = 4 * beat
    n = int(sure * SR)
    M = np.zeros((n + SR, 2)); E = np.zeros((n + SR, 2))
    # arpej deseni (16'lık) — tohuma göre
    desen = [[0, 1, 2, 1, 0, 2, 1, 2], [0, 2, 1, 2, 0, 1, 2, 1], [0, 1, 2, 3, 2, 1, 0, 1]][(h >> 16) % 3]
    nbar = int(sure / bar) + 2
    for b in range(nbar):
        kok, tur = prog[b % len(prog)]
        ak = _akor(kok, tur); t0 = b * bar
        # pad
        for m in ak:
            _ekle(M, t0 * SR, 0.10 * _ton(_hz(m + 12), bar + 0.3, 'pad', r=bar * 0.9, a=0.25), pan=rng.uniform(-0.4, 0.4))
        # bas
        for k in range(4):
            if k == 3 and b % 2: continue
            _ekle(M, (t0 + k * beat) * SR, 0.32 * _ton(_hz(kok - 12), beat * 0.9, 'sin', r=0.22, a=0.01))
        # arpej (8'lik)
        for k in range(8):
            idx = desen[k]; m = (ak + [ak[0] + 12])[idx] + 24
            _ekle(M, (t0 + k * beat / 2) * SR, 0.13 * _ton(_hz(m), 0.4, lead, r=0.16), pan=(-0.35 if k % 2 else 0.35))
        # davul: ilk 1 ölçü hafif giriş
        for k in range(4):
            tt = t0 + k * beat
            if k in (0, 2): _ekle(M, tt * SR, 0.55 * _kick() * (0.6 if b == 0 else 1))
            if k in (1, 3) and b > 0: _ekle(M, tt * SR, 0.45 * _clap(rng))
            for e in (0, 0.5):
                _ekle(M, (tt + e * beat) * SR, _hat(rng, 0.5 if e else 0.3), pan=0.2)
    M = M[:n]
    # efektler + efekt anında müziği hafif kıs (ducking)
    duck = np.ones(n)
    for t, tur in olaylar:
        x = _sfx(tur, rng); i = int(t * SR)
        _ekle(E, i, efekt_seviye * x, pan=0.0)
        if tur in ('final', 'bitti'):
            L = int(0.9 * SR); s = max(0, i); e = min(n, s + L)
            duck[s:e] = np.minimum(duck[s:e], 0.55 + 0.45 * np.linspace(0, 1, e - s))
    E = E[:n]
    out = M * muzik_seviye * duck[:, None] + E
    # giriş/çıkış fade
    fi = int(0.25 * SR); fo = int(0.9 * SR)
    out[:fi] *= np.linspace(0, 1, fi)[:, None]; out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out = np.tanh(out * 1.2)  # yumuşak limiter
    out *= 0.89 / max(1e-6, np.abs(out).max())
    pcm = (out * 32767).astype('<i2')
    with wave.open(yol, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return yol
