#!/usr/bin/env python3
"""Tur bölümlerindeki kelime tekrarını azaltır (levelTiers). Uygulama güncellemesi gerektirmez.

Sorun: bir oyuncu 600 bölümlük turunda KATAR'ı ~25, TARAK/AKTAR'ı ~20 kez görüyordu; aynı harf setiyle 40-57 bölüm.
Yöntem: her kademede (0 kolay, 1 orta, 2 zor) bir ızgara kelimesinin en fazla TAVAN kez geçmesi hedeflenir. Tavanı en çok
aşan bölümlerden başlayarak bölüm, AYNI kimlik, AYNI şehir kelimesi (tohum), AYNI harf sayısı ve yakın kelime sayısı/
uzunluğuyla yeniden üretilir (zorluk korunur). Yerleşim ve "ızgarada kazara kelime oluşmasın" kontrolü gece bulmaca
üreticisinin (gunluk.py) aynı fonksiyonlarıyla yapılır. Aynı kademede aynı harf seti tekrar edilmez. Yeni bölüm eskisinden
daha az tekrar içermiyorsa eskisi kalır. Deterministik (bölüm kimliğiyle tohumlanır).

  tekrar_azalt.py GİRDİ.json ÇIKTI.json [--tavan 6] [--rapor]
"""
import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gunluk import LET, izgara_temiz, yerlesim  # noqa: E402


def anahtar(harfler):
    return ''.join(sorted(harfler))


class Sozluk:
    """Harf setine göre dizinli sözlük: bir harf setinden yazılabilen kelimeler alt kümeler üzerinden bulunur."""

    def __init__(self, kelimeler):
        self.liste = sorted(set(kelimeler))
        self.dizin = defaultdict(list)
        for w in self.liste:
            self.dizin[anahtar(w)].append(w)
        self._onbellek = {}

    def yazilabilen(self, harfler, en_az=4, en_cok=8):
        k = (anahtar(harfler), en_az, en_cok)
        if k not in self._onbellek:
            s = sorted(harfler); out = set()
            for n in range(en_az, min(en_cok, len(s)) + 1):
                for alt in set(combinations(s, n)):
                    out.update(self.dizin.get(''.join(alt), ()))
            self._onbellek[k] = out
        return self._onbellek[k]


class Kademe:
    """Bir kademenin kelime ve harf seti sayaçları."""

    def __init__(self, bolumler):
        self.kelime = Counter(g[0] for r in bolumler for g in r[3])
        self.harf = Counter(anahtar(r[0]) for r in bolumler)

    def cikar(self, r):
        self.kelime.subtract(g[0] for g in r[3]); self.harf[anahtar(r[0])] -= 1

    def ekle(self, r):
        self.kelime.update(g[0] for g in r[3]); self.harf[anahtar(r[0])] += 1

    def kotuluk(self, r, tavan):
        """Bölümün tekrar puanı (sayaçta bölümün kendisi de varken)."""
        tohum = r[5] if len(r) > 5 else ''
        p = sum(max(0, self.kelime[g[0]] - tavan) for g in r[3] if g[0] != tohum)
        return p + (3 if self.harf[anahtar(r[0])] > 1 else 0)


ILLER = None


def il_adlari():
    """81 il adı: ızgaraya kelime olarak girmez (şehir kelimesi mekaniğini karıştırmasın); bonus olarak kabul edilir."""
    global ILLER
    if ILLER is None:
        tr = str.maketrans({'i': 'İ', 'ı': 'I'})
        ILLER = {v.translate(tr).upper() for v in json.load(open(Path(__file__).with_name('iller.json'), encoding='utf-8')).values()}
    return ILLER


def uret(orijinal, kademe, sozluk, tavan, rnd):
    """Aynı tohum ve harf sayısıyla daha az tekrarlı bir bölüm; bulamazsa None. kademe'de orijinal ÇIKARILMIŞ olmalı."""
    n = len(orijinal[0]); m = len(orijinal[3])
    uzun = sorted((len(g[0]) for g in orijinal[3]), reverse=True)
    tohum = orijinal[5] if len(orijinal) > 5 and orijinal[5] else None
    if tohum:
        tohumlar = [tohum]
    else:  # şehir kelimesiz bölüm: en uzun kelime boyunda, az kullanılmış bir sözlük kelimesi
        aday = [w for w in sozluk.liste if len(w) == uzun[0] and kademe.kelime[w] < tavan]
        rnd.shuffle(aday); tohumlar = sorted(aday, key=lambda w: kademe.kelime[w])[:12]
    en_iyi = None
    for t in tohumlar:
        k = n - len(t)
        if k < 0:
            continue
        secenek = [()]
        if k >= 1: secenek += [(a,) for a in LET]
        if k >= 2: secenek += [(a, b) for i, a in enumerate(LET) for b in LET[i:]]
        if k >= 3: secenek += [tuple(rnd.sample(LET[:18], k)) for _ in range(300)]
        secenek = [e for e in secenek if len(t) + len(e) == n]
        rnd.shuffle(secenek)
        # 1. aşama (hızlı): her harf seti için taze (tavanı aşmamış) kelimeler ve zenginlik puanı
        adaylar = []
        for ek in secenek[:400]:
            harfler = t + ''.join(ek)
            if kademe.harf[anahtar(harfler)] > 0:
                continue
            taze = [w for w in sozluk.yazilabilen(harfler) if w != t and kademe.kelime[w] < tavan and w not in il_adlari()]
            if len(taze) < m - 2:
                continue
            adaylar.append((sum(len(w) for w in taze) - 2 * sum(kademe.kelime[w] for w in taze) / max(1, tavan), harfler, taze))
        adaylar.sort(key=lambda x: -x[0])
        # 2. aşama (pahalı): en iyi 8 harf seti için ızgara yerleşimi
        for _, harfler, taze in adaylar[:8]:
            # uzun kelimeler önce (zorluk korunsun), eşitlikte az kullanılan; 4 harfliler orijinaldekinden en çok 1 fazla
            taze.sort(key=lambda w: (-len(w), kademe.kelime[w], rnd.random()))
            dort_sinir = sum(1 for x in uzun if x <= 4) + 1
            izgara = [t]
            for w in taze[:40]:
                if len(izgara) >= m + 1:
                    break
                if len(w) <= 4 and sum(1 for x in izgara if len(x) <= 4) >= dort_sinir:
                    continue
                deneme = izgara + [w]; lay = yerlesim(deneme)
                if lay and izgara_temiz(lay, deneme) and lay['w'] <= 8 and lay['h'] <= 9:
                    izgara = deneme
            if len(izgara) < max(3, m - 1):
                continue
            uz2 = sorted((len(w) for w in izgara), reverse=True)
            fark = abs(sum(uz2) - sum(uzun)) / max(1, sum(uzun))
            if fark > 0.2:   # toplam harf yükü ±%20 içinde kalsın (zorluk)
                continue
            puan = sum(max(0, kademe.kelime[w] + 1 - tavan) for w in izgara if w != t) * 10 + fark * 5 + \
                sum(kademe.kelime[w] for w in izgara if w != t) * 0.1 + abs(len(izgara) - m)
            if en_iyi is None or puan < en_iyi[0]:
                en_iyi = (puan, harfler, izgara)
        if en_iyi and en_iyi[0] < 1:
            break
    if en_iyi is None:
        return None
    _, harfler, izgara = en_iyi
    lay = yerlesim(izgara)
    hl = list(harfler); rnd.shuffle(hl)
    if ''.join(hl) == (tohum or izgara[0]):
        hl.reverse()
    bonus = sorted((w for w in sozluk.yazilabilen(harfler, 4, 99) if w not in izgara), key=lambda w: (len(w), w))
    yeni = [''.join(hl), lay['w'], lay['h'], [[w, x, y, bool(v)] for w, x, y, v in lay['words']], bonus, orijinal[5] if len(orijinal) > 5 else '']
    if len(orijinal) > 6:
        yeni.append(orijinal[6])
    return yeni


def azalt(doc, tavan=6, en_cok_tur=3, yaz=print):
    sozluk = Sozluk(doc['dictionary'])
    degisen = 0
    for t in range(3):
        bolumler = [r for p in doc['levelTiers'].values() if len(p) > t for r in p[t]]
        kad = Kademe(bolumler)
        for tur in range(en_cok_tur):
            sira = sorted(((kad.kotuluk(r, tavan), i) for i, r in enumerate(bolumler)), reverse=True)
            sira = [(k, i) for k, i in sira if k > 0]
            if not sira:
                break
            bu_tur = 0
            for _, i in sira:
                r = bolumler[i]
                once = kad.kotuluk(r, tavan)
                if once <= 0:
                    continue
                kad.cikar(r)
                rnd = random.Random(f'{r[6] if len(r) > 6 else i}-{t}-{tur}')
                yeni = uret(r, kad, sozluk, tavan, rnd)
                if yeni is not None:
                    kad.ekle(yeni)
                    if kad.kotuluk(yeni, tavan) < once:
                        r[:] = yeni; bu_tur += 1
                        continue
                    kad.cikar(yeni)
                kad.ekle(r)
            degisen += bu_tur
            yaz(f'kademe {t} tur {tur}: {bu_tur} bölüm yenilendi · tavanı aşan kelime: '
                f'{sum(1 for w, v in kad.kelime.items() if v > tavan)} · en sık: {kad.kelime.most_common(4)}')
            if bu_tur == 0:
                break
    return degisen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('girdi'); ap.add_argument('cikti'); ap.add_argument('--tavan', type=int, default=6)
    a = ap.parse_args()
    doc = json.load(open(a.girdi, encoding='utf-8'))
    n = azalt(doc, a.tavan)
    open(a.cikti, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(f'toplam {n} bölüm yenilendi → {a.cikti}')


if __name__ == '__main__':
    main()
