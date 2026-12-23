"""İstanbul'un (yeni oyuncunun ilk ili) ilk 3 bölümünü öğretici, kolay bölümlerle değiştirir; kimlikler yerinde kalır.
Bir de Balıkesir'de tekrar eden bölümü (aynı harf seti) ayırır."""
import json, random, sys, collections
yol = sys.argv[1]
d = json.load(open(yol))

def yerlestir(kelimeler):
    """İlk kelime yatay; diğerleri onu dikey keser. Dikeyler arasında en az bir sütun boşluk."""
    ana = kelimeler[0]
    hucre = {(i, 0): ch for i, ch in enumerate(ana)}
    yer = [[ana, 0, 0, False]]
    kullanilan = set()
    for w in kelimeler[1:]:
        ok = False
        for col in range(len(ana)):
            if any(abs(col - c) <= 1 for c in kullanilan):
                continue
            for k, ch in enumerate(w):
                if ana[col] != ch:
                    continue
                y0 = -k
                hucreler = {(col, y0 + i): w[i] for i in range(len(w))}
                if any(c in hucre and hucre[c] != v for c, v in hucreler.items()):
                    continue
                # ana satır dışında yatay komşu olmasın
                if any((cx + dx, cy) in hucre for (cx, cy) in hucreler if cy != 0 for dx in (-1, 1)):
                    continue
                hucre.update(hucreler); yer.append([w, col, y0, True]); kullanilan.add(col); ok = True
                break
            if ok:
                break
        if not ok:
            raise SystemExit(f'yerleşmedi: {w}')
    miny = min(y for _, y in hucre)
    for p in yer:
        p[2] -= miny
    w = max(x for x, _ in hucre) + 1
    h = max(y for _, y in hucre) - miny + 1
    return w, h, yer

def karistir(harfler, kelimeler, tohum):
    r = random.Random(tohum)
    h = list(harfler)
    while True:
        r.shuffle(h)
        s = ''.join(h)
        if not any(k in s for k in kelimeler):
            return s

GIRIS = [
    ('KALEM', ['ELMA', 'KALE'], ['KALEM', 'ALEM', 'KEMAL']),
    ('ÇİLEK', ['ÇİLEK', 'KEÇİ', 'İLKE'], ['ELÇİ']),
    ('KARNE', ['KARNE', 'KARE', 'RENK'], ['NARE', 'KENAR', 'EKRAN']),
]
t0 = d['levelTiers']['34'][0]
for i, (harf, kel, bonus) in enumerate(GIRIS):
    w, h, yer = yerlestir(kel)
    lid = t0[i][6]
    dic = set(d['dictionary'])
    bonus = [b for b in bonus if b in dic]
    t0[i] = [karistir(harf, kel, i), w, h, yer, bonus, '', lid]
    print(lid, t0[i])

# Balıkesir: ilk 4 bölümde aynı harf seti tekrar etmesin
t = d['levelTiers']['10'][0]
gor = set()
for i in range(4):
    sig = ''.join(sorted(t[i][0]))
    if sig in gor:
        for j in range(4, len(t)):
            s2 = ''.join(sorted(t[j][0]))
            if s2 not in gor and len(t[j][0]) <= 6:
                a, b = t[i][6], t[j][6]
                t[i], t[j] = t[j], t[i]
                t[i][6], t[j][6] = a, b
                print('Balıkesir', i, '<->', j, t[i][0])
                break
        sig = ''.join(sorted(t[i][0]))
    gor.add(sig)
json.dump(d, open(yol, 'w'), ensure_ascii=False, separators=(',', ':'))
