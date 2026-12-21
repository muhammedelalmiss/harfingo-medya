#!/usr/bin/env python3
"""Efsane kademesi (6. kademe, levelTiers[plaka][5]) üretir: turun ~200. bölümünden sonrası için çok zor bölümler.

Kademe 4 ortalama 8,5 harf / 7 kelime. Efsane: 9 harf, 9-12 kelime, ızgarada daha az bilinen kelimeler de
(bilinirlik eşiği 2,8), en uzun kelime 7-9 harf. İl başına 8 bölüm. Var olan kademelere dokunmaz.

  efsane_uret.py levels.json [il_başına=8] [kademe=5] [çıktı]
    kademe 5: Efsane (Türkiye Turu'nun ~200. bölümünden sonrası), en az 9 kelime
    kademe 6: Usta Turu (81 il bittikten sonra), en az 9 kelime, daha az bilinen kelimeler de
"""
import json, random, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gunluk as G

G.ASAMA[3] = (9, 9, 12)


ESIK = 2.8


def izgara_sozlugu_efsane(kelimeler, tohum):
    G.izgara_sozlugu([], 2, '')  # kuralları yükle
    yasak, _gundelik, puan, _esik = G._KURAL
    return [(w, G.Counter(w)) for w in kelimeler if w == tohum or (w not in yasak and puan.get(w, 0.0) >= ESIK)]


def bulmaca9(tohum, sozluk, rnd, yasak):
    boy, mn, mx = G.ASAMA[3]
    k = boy - len(tohum)
    if k < 0:
        return None
    LET = G.LET
    secenek = [()] if k == 0 else []
    if k == 1: secenek += [(a,) for a in LET]
    if k == 2: secenek += [(a, b) for i, a in enumerate(LET) for b in LET[i:]]
    if k >= 3: secenek += [tuple(rnd.sample(LET[:16], k)) for _ in range(300)]
    rnd.shuffle(secenek)
    secenek = [e for e in secenek if ''.join(sorted(tohum + ''.join(e))) not in yasak]
    en_iyi = None
    for ek in secenek[:260]:
        c = G.Counter(tohum) + G.Counter(ek)
        havuz = [w for w, wc in sozluk if w != tohum and not (wc - c)]
        sc = len(havuz) + sum(len(w) - 4 for w in havuz) * 0.7
        if en_iyi is None or sc > en_iyi[0]:
            en_iyi = (sc, ek, havuz)
    if en_iyi is None:
        return None
    _, ek, havuz = en_iyi
    havuz.sort(key=lambda w: (-len(w), rnd.random()))
    izgara = [tohum]
    for w in havuz[:45]:
        if len(izgara) >= mx:
            break
        t = izgara + [w]
        lay = G.yerlesim(t)
        if lay and G.izgara_temiz(lay, t) and lay['w'] <= 9 and lay['h'] <= 9:
            izgara = t
    if len(izgara) < mn:
        return None
    lay = G.yerlesim(izgara)
    harfler = list(tohum) + list(ek)
    rnd.shuffle(harfler)
    if ''.join(harfler) == tohum:
        harfler.reverse()
    return [''.join(harfler), lay['w'], lay['h'], [[w, x, y, bool(v)] for w, x, y, v in lay['words']],
            [w for w in havuz if w not in izgara], tohum]


def main():
    yol = sys.argv[1]
    adet = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    kademe = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    cikti = sys.argv[4] if len(sys.argv) > 4 else yol
    global ESIK
    if kademe == 6:
        G.ASAMA[3] = (9, 9, 13)
        ESIK = 2.6   # Usta: daha az bilinen kelimeler de ızgarada
    doc = json.load(open(yol, encoding='utf-8'))
    sozluk_k = sorted({w for w in doc['dictionary'] if len(w) >= 4})
    kullanilan = {G.anahtar(L) for tiers in doc['levelTiers'].values() for k, t in enumerate(tiers) if k != kademe for L in t}
    t0 = time.time()
    for plaka in sorted(doc['levelTiers'], key=int):
        tiers = doc['levelTiers'][plaka]
        rnd = random.Random(f'efsane{kademe}-{plaka}')
        tohumlar = [w for w in G.il_kelimeleri(doc, plaka) if 7 <= len(w) <= 9]
        sozluk = izgara_sozlugu_efsane(sorted(set(sozluk_k) | set(tohumlar)), '')
        genel = [w for w, _ in sozluk if 7 <= len(w) <= 9]
        seviyeler = []
        adaylar = tohumlar + rnd.sample(genel, min(len(genel), 120))
        for t in adaylar:
            if len(seviyeler) >= adet:
                break
            if any(L[5] == t for L in seviyeler):
                continue
            L = bulmaca9(t, izgara_sozlugu_efsane(sorted(set(sozluk_k) | set(tohumlar)), t), rnd, kullanilan)
            if not L or G.anahtar(L) in kullanilan:
                continue
            if t not in tohumlar:
                L[5] = ''
            kullanilan.add(G.anahtar(L))
            seviyeler.append(L)
        # Zorluk sırası: az kelimeliden çok kelimeliye
        seviyeler.sort(key=lambda L: (len(L[3]), max(len(w[0]) for w in L[3])))
        if not seviyeler:
            raise SystemExit(f'{plaka}: hiç bölüm üretilemedi (boş kademe içeriği geçersiz kılar)')
        if len(tiers) < kademe:
            raise SystemExit(f'{plaka}: önce {len(tiers)}. kademe üretilmeli')
        if len(tiers) == kademe:
            tiers.append(seviyeler)
        else:
            tiers[kademe] = seviyeler
        print(f'{plaka}: {len(seviyeler)} bölüm, kelime {[len(L[3]) for L in seviyeler]} ({time.time() - t0:.0f} sn)', flush=True)
    json.dump(doc, open(cikti, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
