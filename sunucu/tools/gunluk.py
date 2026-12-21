#!/usr/bin/env python3
"""Günün Şehri için her gün yeni bulmaca üretir ve içeriğe ekler.

Uygulama her gün bir ili gösterir (dailyPlateFor) ve o ilin dailyCity[plaka] altındaki 3 bulmacasını
(kolay/orta/zor) oynatır. Bir il 81 günde bir döner; bu araç, sırası 2-8 gün sonra gelecek iller için
o ilin kelimelerinden yeni 3 bulmaca üretir. Böylece aynı il bir sonraki gelişinde farklı bulmacalarla gelir.

  gunluk.py uret      TABAN.json DURUM_KLASÖRÜ          → yeni bulmacaları üretir (durum klasörüne yazar)
  gunluk.py birlestir TABAN.json DURUM_KLASÖRÜ ÇIKTI.json [YAYINDAKİ.json]
                                                        → taban içerik + üretilenler = yayınlanacak içerik
  gunluk.py takvim YYYY-AA-GG [GÜN]                      → o günden itibaren oyunun Günün Şehri takvimi (plaka, il)
"""
import hashlib, json, os, random, sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

TR = timezone(timedelta(hours=3))
ILLER = json.load(open(Path(__file__).with_name('iller.json'), encoding='utf-8'))
LET = 'AEİILRNKMTSUODYBGÇŞZHPCVFÖÜĞ'
ASAMA = {0: (6, 4, 5), 1: (7, 5, 6), 2: (9, 7, 8)}  # harf sayısı, en az / en çok kelime
ILERI = range(2, 9)  # bugünden 2-8 gün sonrası (bugün ve yarın oynanan bulmacalara dokunulmaz)

# ---- Uygulamadaki gün → il hesabı (lib/data/levels.dart: dayIndex / dailyPlateFor) ----
def gun_no(d: date) -> int:
    return (d - date(2026, 1, 1)).days

def gunun_ili(d: date) -> int:
    n = gun_no(d); tur = n // 81
    plakalar = sorted((int(p) for p in ILLER), key=lambda a: (a * 7919 + tur * 104729) % 1009)
    return plakalar[n % 81]

# ---- Bulmaca yerleşimi (oyundaki crossword.dart ile aynı kurallar) ----
def _yerlestir(ws, dikey_bas):
    cells = {}; placed = []; b = [0, 0, 0, 0]; inter = 0
    def put(w, x, y, v):
        for i, ch in enumerate(w):
            cx = x if v else x + i; cy = y + i if v else y
            c = cells.setdefault((cx, cy), {'ch': ch, 'h': False, 'v': False})
            c['v' if v else 'h'] = True
            b[0] = min(b[0], cx); b[1] = min(b[1], cy); b[2] = max(b[2], cx); b[3] = max(b[3], cy)
        placed.append((w, x, y, v))
    def check(w, x, y, v):
        dx, dy = (0, 1) if v else (1, 0)
        if (x - dx, y - dy) in cells or (x + dx * len(w), y + dy * len(w)) in cells: return -1
        n = 0
        for i, ch in enumerate(w):
            cx, cy = x + dx * i, y + dy * i; c = cells.get((cx, cy))
            if c:
                if c['ch'] != ch or c['v' if v else 'h']: return -1
                n += 1
            elif (cx + dy, cy + dx) in cells or (cx - dy, cy - dx) in cells: return -1
        return -1 if n == len(w) else n
    put(ws[0], 0, 0, dikey_bas)
    for w in ws[1:]:
        best = None
        for (cx, cy), c in list(cells.items()):
            for i, ch in enumerate(w):
                if ch != c['ch']: continue
                for v in (False, True):
                    if c['v' if v else 'h']: continue
                    x = cx if v else cx - i; y = cy - i if v else cy
                    it = check(w, x, y, v)
                    if it < 1: continue
                    ex = x if v else x + len(w) - 1; ey = y + len(w) - 1 if v else y
                    bw = max(b[2], ex) - min(b[0], x) + 1; bh = max(b[3], ey) - min(b[1], y) + 1
                    s = it * 20 - bw * bh - max(0, bw - 8) * 30 - abs(bw - bh) * 2
                    if best is None or s > best[3]: best = (x, y, v, s, it)
        if best is None: return None
        inter += best[4]; put(w, best[0], best[1], best[2])
    return dict(words=[(w, x - b[0], y - b[1], v) for w, x, y, v in placed], w=b[2] - b[0] + 1, h=b[3] - b[1] + 1, inter=inter)

def _rng(s):
    while True:
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        yield s / 4294967296

def yerlesim(words):
    best = bs = None
    for a in range(80):
        r = _rng(a * 7919 + 13)
        ws = sorted(words, key=lambda w: -len(w))
        if a > 1:
            f = ws.pop(0)
            for i in range(len(ws) - 1, 0, -1):
                j = int(next(r) * (i + 1)); ws[i], ws[j] = ws[j], ws[i]
            ws.insert(0, f)
        res = _yerlestir(ws, a % 2 == 1)
        if not res: continue
        sc = res['w'] * res['h'] + max(0, res['w'] - 8) * 40 + abs(res['w'] - res['h']) * 2 - res['inter'] * 4
        if best is None or sc < bs: best, bs = res, sc
    return best

def izgara_temiz(lay, words):
    """Izgarada kelime listesinde olmayan kazara bir kelime oluşmuyor mu?"""
    g = {}
    for w, x, y, v in lay['words']:
        for i, ch in enumerate(w):
            k = (x, y + i) if v else (x + i, y)
            if k in g and g[k] != ch: return False
            g[k] = ch
    runs = []
    for y in range(lay['h']):
        s = ''
        for x in range(lay['w'] + 1):
            ch = g.get((x, y))
            if ch: s += ch
            else:
                if len(s) > 1: runs.append(s)
                s = ''
    for x in range(lay['w']):
        s = ''
        for y in range(lay['h'] + 1):
            ch = g.get((x, y))
            if ch: s += ch
            else:
                if len(s) > 1: runs.append(s)
                s = ''
    return sorted(runs) == sorted(words)

# ---- Üretim ----
def bulmaca(tohum, asama, sozluk, rnd, yasak=frozenset()):
    boy, mn, mx = ASAMA[asama]
    boy = max(boy, len(tohum) + 1) if asama < 2 else max(boy, min(9, len(tohum) + 1))
    k = boy - len(tohum)
    secenek = [()]
    if k >= 1: secenek += [(a,) for a in LET]
    if k >= 2: secenek += [(a, b) for i, a in enumerate(LET) for b in LET[i:]]
    if k >= 3: secenek += [tuple(rnd.sample(LET[:16], k)) for _ in range(250)]
    rnd.shuffle(secenek)
    en_iyi = None
    secenek = [e for e in secenek if ''.join(sorted(tohum + ''.join(e))) not in yasak]
    for ek in secenek[:260]:
        c = Counter(tohum) + Counter(ek)
        havuz = [w for w, wc in sozluk if w != tohum and not (wc - c)]
        sc = len(havuz) + sum(len(w) - 4 for w in havuz) * 0.5
        if en_iyi is None or sc > en_iyi[0]: en_iyi = (sc, ek, havuz)
    if en_iyi is None: return None
    _, ek, havuz = en_iyi
    havuz.sort(key=lambda w: (-len(w), rnd.random()))
    izgara = [tohum]
    for w in havuz[:30]:
        if len(izgara) >= mx: break
        t = izgara + [w]; lay = yerlesim(t)
        if lay and izgara_temiz(lay, t) and lay['w'] <= 9 and lay['h'] <= 9: izgara = t
    if len(izgara) < mn: return None
    lay = yerlesim(izgara)
    harfler = list(tohum) + list(ek); rnd.shuffle(harfler)
    if ''.join(harfler) == tohum: harfler.reverse()
    return [''.join(harfler), lay['w'], lay['h'], [[w, x, y, bool(v)] for w, x, y, v in lay['words']],
            [w for w in havuz if w not in izgara], tohum]

_KURAL = None


def izgara_sozlugu(kelimeler, asama, tohum):
    """Izgaraya girebilecek kelimeler (kelime_kurallari.json): yasak liste ve il adları dışarıda, bilinirlik eşiği
    aşamaya göre (0 kolay → 2 zor). Tohum (şehir kelimesi) her zaman girer. Bonus için uygulama tüm sözlüğü kabul eder."""
    global _KURAL
    if _KURAL is None:
        d = Path(__file__).resolve().parent
        k = json.load(open(d / 'kelime_kurallari.json', encoding='utf-8'))
        p = json.load(open(d / 'kelime_puanlari.json', encoding='utf-8'))
        tr = str.maketrans({'i': 'İ', 'ı': 'I'})
        yasak = set(k['izgaraya_girmez']) | {v.translate(tr).upper() for v in ILLER.values()}
        _KURAL = (yasak, set(k['gundelik_nadir']), p, {0: 3.8, 1: 3.4, 2: 3.0})
    yasak, gundelik, puan, esik = _KURAL
    out = []
    for w in kelimeler:
        b = 3.1 if w in gundelik and asama == 2 else puan.get(w, 0.0)
        if w == tohum or (w not in yasak and b >= esik[asama]):
            out.append((w, Counter(w)))
    return out


def il_kelimeleri(taban, plaka):
    s = set()
    for t in taban['levelTiers'].get(plaka, []):
        for L in t:
            if len(L) > 5 and L[5]: s.add(L[5])
    for L in taban['dailyCity'].get(plaka, []):
        if len(L) > 5 and L[5]: s.add(L[5])
    return sorted(w for w in s if 4 <= len(w) <= 8)

def anahtar(L): return ''.join(sorted(L[0]))

def uret(taban_yol, durum_dir):
    taban = json.load(open(taban_yol, encoding='utf-8'))
    durum_dir = Path(durum_dir); durum_dir.mkdir(parents=True, exist_ok=True)
    dp = durum_dir / 'gunluk.json'
    durum = json.load(open(dp, encoding='utf-8')) if dp.exists() else {'iller': {}}
    sozluk_k = sorted({w for w in taban['dictionary'] if len(w) >= 4})
    kullanilan = {anahtar(L) for tiers in taban['levelTiers'].values() for t in tiers for L in t}
    kullanilan |= {anahtar(L) for L in taban['dailyData']}
    kullanilan |= {anahtar(L) for v in taban['dailyCity'].values() for L in v}
    kullanilan |= {anahtar(L) for v in durum['iller'].values() for L in v['seviyeler']}
    bugun = datetime.now(TR).date(); yapilan = []
    for g in ILERI:
        gun = bugun + timedelta(days=g); plaka = str(gunun_ili(gun))
        if durum['iller'].get(plaka, {}).get('gun') == gun.isoformat():
            continue
        rnd = random.Random(f'{plaka}-{gun.isoformat()}')
        tohumlar = il_kelimeleri(taban, plaka)
        sozluk_tam = sorted(set(sozluk_k) | set(tohumlar))
        onceki = {L[5] for L in durum['iller'].get(plaka, {}).get('seviyeler', [])}
        seviyeler = []
        for asama in range(3):
            adaylar = sorted(tohumlar, key=lambda w: (len(w) if asama < 2 else -len(w), w in onceki, rnd.random()))
            adaylar = [w for w in adaylar if not any(w == L[5] for L in seviyeler)]
            if asama == 1: adaylar = sorted(adaylar, key=lambda w: (abs(len(w) - 6), w in onceki, rnd.random()))
            L = None
            for t in adaylar[:6] + rnd.sample([w for w, _ in izgara_sozlugu(sozluk_tam, asama, '') if len(w) in (5, 6, 7)], 20):
                L = bulmaca(t, asama, izgara_sozlugu(sozluk_tam, asama, t), rnd, kullanilan)
                if L and anahtar(L) not in kullanilan: break
                L = None
            if L is None: break
            if L[5] not in tohumlar: L[5] = ''
            kullanilan.add(anahtar(L)); seviyeler.append(L)
        if len(seviyeler) == 3:
            durum['iller'][plaka] = {'gun': gun.isoformat(), 'seviyeler': seviyeler,
                                    'uretildi': datetime.now(TR).isoformat(timespec='seconds')}
            yapilan.append((gun, plaka, seviyeler))
    if yapilan:
        tmp = dp.with_suffix('.tmp'); json.dump(durum, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, dp)
    for gun, plaka, sv in yapilan:
        print(f"{gun.strftime('%d.%m')} {ILLER[plaka]}: " + ' / '.join(f"{L[5] or '-'} ({len(L[0])} harf, {len(L[3])} kelime)" for L in sv))
    return yapilan

def birlestir(taban_yol, durum_dir, cikti, yayindaki=None):
    doc = json.load(open(taban_yol, encoding='utf-8'))
    dp = Path(durum_dir) / 'gunluk.json'
    if dp.exists():
        for plaka, v in json.load(open(dp, encoding='utf-8'))['iller'].items():
            if plaka in doc['dailyCity'] and len(v['seviyeler']) == 3:
                doc['dailyCity'][plaka] = v['seviyeler']
    # Sunucunun gerektikçe ürettiği ek Usta Turu kademeleri (harfingo-usta): her biri 81 ilin tamamını içermeli.
    ek = Path(durum_dir) / 'usta-kademeler.json'
    if ek.exists():
        try:
            for kd in json.load(open(ek, encoding='utf-8'))['kademeler']:
                tl = doc['levelTiers']
                if set(kd) != set(tl) or not all(kd.values()) or len({len(t) for t in tl.values()}) != 1:
                    break
                for plaka, seviyeler in kd.items():
                    tl[plaka].append(seviyeler)
        except (OSError, ValueError, KeyError, TypeError):
            pass
    govde = {k: v for k, v in doc.items() if k not in ('format', 'version', 'hash')}
    h = hashlib.sha256(json.dumps(govde, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()[:12]
    surum = datetime.now(timezone.utc).strftime('%Y%m%d%H%M')
    try:
        y = json.load(open(yayindaki, encoding='utf-8')) if yayindaki else None
        if y and y.get('hash') == h: surum = y['version']           # içerik aynıysa sürüm de aynı kalsın
        elif y and str(y.get('version')) >= surum: surum = str(int(y['version']) + 1)
    except (OSError, ValueError, KeyError):
        pass
    out = {'format': 1, 'version': surum, 'hash': h, **govde}
    tmp = cikti + '.tmp'
    open(tmp, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    os.replace(tmp, cikti)

if __name__ == '__main__':
    if sys.argv[1] == 'uret':
        uret(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'takvim':
        bas = date.fromisoformat(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 7
        for i in range(n):
            g = bas + timedelta(days=i); p = gunun_ili(g)
            print(f"{g.isoformat()} {p} {ILLER[str(p)]}")
    elif sys.argv[1] == 'birlestir':
        birlestir(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else None)
