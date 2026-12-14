#!/usr/bin/env python3
"""Tur bölümlerini (levelTiers) baştan kurar: kolaydan zora rampa, bilinen kelimeler, en az tekrar.
Uygulama güncellemesi gerektirmez; bölüm kimlikleri ve il başına bölüm sayıları korunur (ilerleme bozulmaz).

Oyuncu bir il için tek kademe oynar (turdaki sıra 0-1 → kademe 0, 2-24 → 1, 25+ → 2) ve bir ilin o kademedeki
7-8 bölümünü art arda çözer. Bu yüzden kurallar kademe ve il içi sıraya göredir:

  * Rampa: il içi sıra i, f = i/(k-1). Hedef harf ve kelime sayısı f ile artar (HEDEF). Şehir kelimeleri kısadan
    uzuna dizilir; harf sayısı en az şehir kelimesi kadardır.
  * Bilinirlik: ızgaraya yalnız Türkçe metinlerde yeterince sık geçen kelimeler girer (bilinirlik.py, eşik
    kelime_kurallari.json → esik). İl adları (şehir kelimesi değilse), izgaraya_girmez listesi hiç girmez;
    gundelik_nadir listesi yalnız kademe 2'de. Sözlükteki her kelime yine bonus olarak kabul edilir.
  * Tekrar: bir ilin aynı kademesinde aynı kelime iki kez geçmez; kademe genelinde bir kelime en fazla TAVAN kez;
    aynı harf seti kademede bir kez. Şehir kelimeleri il içinde mümkün olduğunca farklıdır (city_words.dart).
  * Yerleşim ve "kazara kelime oluşmasın" kontrolü gunluk.py ile aynıdır.

  icerik_kur.py GİRDİ.json ÇIKTI.json --sehir sehir.json [--kademe 1,2,0]
sehir.json: {"plaka": ["KELİME", ...]} (uygulamadaki city_words.dart'tan).
"""
import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gunluk import LET, izgara_temiz, yerlesim  # noqa: E402
from tekrar_azalt import Sozluk, anahtar, il_adlari  # noqa: E402

KLASOR = Path(__file__).resolve().parent
# kademe: (harf baş, harf son), (kelime baş, kelime son), ort. kelime boyu (baş, son), tavan, en büyük ızgara (en, boy)
HEDEF = {
    0: dict(harf=(5.0, 6.4), kelime=(3.0, 5.0), boy=(4.3, 4.7), tavan=6, izgara=(7, 8)),
    1: dict(harf=(6.0, 7.6), kelime=(4.0, 6.0), boy=(4.6, 5.1), tavan=5, izgara=(8, 9)),
    2: dict(harf=(7.0, 8.6), kelime=(5.0, 7.0), boy=(5.0, 5.7), tavan=5, izgara=(8, 9)),
    # 3 usta, 4 efsane: uygulamanın 2026-12 sürümünden itibaren turun son illerinde (eski sürümler görmez)
    3: dict(harf=(7.6, 9.0), kelime=(5.5, 7.5), boy=(5.2, 6.0), tavan=5, izgara=(8, 9)),
    4: dict(harf=(8.0, 9.0), kelime=(6.0, 8.0), boy=(5.4, 6.3), tavan=5, izgara=(8, 9)),
}
SEHIR_EN_UZUN = {0: 6, 1: 7, 2: 8, 3: 8, 4: 8}  # tercih; il içinde farklılık daha önemli
EN_COK_HARF = 9  # harf çarkı (eski içerikte de en çok 9)


def kurallar():
    k = json.load(open(KLASOR / 'kelime_kurallari.json', encoding='utf-8'))
    p = json.load(open(KLASOR / 'kelime_puanlari.json', encoding='utf-8'))
    return k, p


class Havuz:
    """Kademenin ızgaraya girebilen kelimeleri ve bilinirlikleri."""

    def __init__(self, sozluk_kelimeleri, kademe, kural, puanlar):
        esik = kural['esik'][str(kademe)]
        yasak = set(kural['izgaraya_girmez']) | il_adlari()
        gundelik = set(kural['gundelik_nadir'])
        self.bil = {}
        for w in sozluk_kelimeleri:
            if len(w) < 4 or w in yasak:
                continue
            b = puanlar.get(w, 0.0)
            if w in gundelik:
                if kademe < 2:
                    continue
                b = max(b, 3.1)
            if b >= esik:
                self.bil[w] = b

    def __contains__(self, w):
        return w in self.bil


def hedef(kademe, i, k):
    h = HEDEF[kademe]; f = i / max(1, k - 1)
    ara = lambda ab: ab[0] + (ab[1] - ab[0]) * f  # noqa: E731
    return round(ara(h['harf'])), round(ara(h['kelime'])), ara(h['boy'])


def sehirleri_dagit(sehir, k, kademe, rnd, yaygin=frozenset()):
    """Bir ilin bir kademesindeki k bölüme şehir kelimesi, kısadan uzuna.
    Öncelik: (1) il içinde farklı olsun — oyuncu bu k bölümü art arda oynar; (2) kademeye uygun uzunlukta olsun
    (kolay kademede kısa); (3) birçok ilde ortak olan kelimeler (KALE, KEBAP...) en sona kalsın. Tekrar yalnız ilin
    şehir kelimesi k'den azsa olur ve tekrarlar birbirinden uzak düşer."""
    sinir = SEHIR_EN_UZUN[kademe]
    hepsi = [w for w in dict.fromkeys(sehir) if 4 <= len(w) <= 8]
    if kademe == 0 and sum(len(w) <= 7 for w in hepsi) >= 2:  # giriş kademesinde 8 harfli şehir kelimesi yerine tekrar
        hepsi = [w for w in hepsi if len(w) <= 7]
    rnd.shuffle(hepsi)
    if kademe == 0:
        anahtar_ = lambda w: (len(w) > sinir, w in yaygin, len(w))  # noqa: E731
    elif kademe == 1:
        anahtar_ = lambda w: (len(w) > sinir, w in yaygin, abs(len(w) - 6))  # noqa: E731
    else:
        anahtar_ = lambda w: (w in yaygin, -len(w))  # noqa: E731
    hepsi.sort(key=anahtar_)
    secim = hepsi[:k]
    tekrar = []
    while len(secim) + len(tekrar) < k:
        tekrar += sorted(secim, key=len)[:k - len(secim) - len(tekrar)]
    secim.sort(key=lambda w: (len(w), rnd.random()))
    for w in tekrar:  # tekrar eden kelime, ilk geçtiği yerden en uzak boşluğa
        i = secim.index(w)
        secim.insert(min(len(secim), i + 1 + (len(secim) - i) // 2) if i < len(secim) // 2 else max(0, i // 2), w)
    return secim


class Kurucu:
    def __init__(self, sozluk, havuz, kademe, say, harfset):
        self.sozluk = sozluk; self.havuz = havuz; self.kademe = kademe
        self.say = say; self.harfset = harfset  # kademeler arasında paylaşılabilir
        self.tavan = HEDEF[kademe]['tavan']

    def _taze(self, harfler, tohum, il_kullanilan, tavan):
        return [w for w in self.sozluk.yazilabilen(harfler) if w != tohum and w in self.havuz
                and w not in il_kullanilan and self.say[w] < tavan]

    def _adaylar(self, tohum, n, rnd, tavan):
        """Tohum + ek harfler: (a) sık harflerden kombinasyonlar, (b) taze bir havuz kelimesini tamamlayan harfler."""
        k = n - len(tohum)
        if k < 0:
            return []
        out = set()
        if k == 0:
            out.add(tohum)
        elif k == 1:
            out.update(tohum + a for a in LET)
        elif k == 2:
            out.update(tohum + a + b for i, a in enumerate(LET) for b in LET[i:])
        else:
            for _ in range(250):
                out.add(tohum + ''.join(rnd.sample(LET[:18], k)))
        tc = Counter(tohum)
        kelimeler = [w for w in self.havuz.bil if len(w) <= n and self.say[w] < tavan]
        rnd.shuffle(kelimeler)
        for w in kelimeler[:1500]:
            eksik = Counter(w) - tc
            m = sum(eksik.values())
            if 1 <= m <= k:
                tab = tohum + ''.join(eksik.elements())
                kalan = k - m
                if kalan == 0:
                    out.add(tab)
                else:
                    for _ in range(3):
                        out.add(tab + ''.join(rnd.choice(LET[:16]) for _ in range(kalan)))
        return [h for h in out if anahtar(h) not in self.harfset]

    def bolum(self, tohum, n, m, boy, il_kullanilan, rnd, izgara_siniri, tavan=None):
        tavan = tavan or self.tavan
        adaylar = []
        for harfler in self._adaylar(tohum, n, rnd, tavan):
            taze = self._taze(harfler, tohum, il_kullanilan, tavan)
            if len(taze) < m - 1:
                continue
            taze.sort(key=lambda w: (self.say[w], -self.havuz.bil[w]))
            sec = taze[:max(m + 2, 6)]
            sc = (sum(self.havuz.bil[w] for w in sec[:m - 1]) - 1.5 * sum(self.say[w] for w in sec[:m - 1])
                  - 0.6 * abs(sum(len(w) for w in sec[:m - 1]) / max(1, m - 1) - boy) * (m - 1)
                  + 0.3 * min(len(taze), m + 3))
            adaylar.append((sc, harfler, taze))
        adaylar.sort(key=lambda x: -x[0])
        en_iyi = None
        for _, harfler, taze in adaylar[:10]:
            sira = sorted(taze, key=lambda w: (self.say[w] * 2 - self.havuz.bil[w] + abs(len(w) - boy) * 0.8, rnd.random()))
            izgara = [tohum]
            for w in sira[:30]:
                if len(izgara) >= m:
                    break
                deneme = izgara + [w]; lay = yerlesim(deneme)
                if lay and izgara_temiz(lay, deneme) and lay['w'] <= izgara_siniri[0] and lay['h'] <= izgara_siniri[1]:
                    izgara = deneme
            if len(izgara) < m:
                continue
            digerleri = izgara[1:]
            ort = sum(len(w) for w in izgara) / len(izgara)
            puan = (sum(self.say[w] for w in digerleri) * 2 - sum(self.havuz.bil[w] for w in digerleri) / len(digerleri) * 2
                    + abs(ort - boy) * 3)
            if en_iyi is None or puan < en_iyi[0]:
                en_iyi = (puan, harfler, izgara)
            if puan < -8:
                break
        if en_iyi is None:
            return None
        _, harfler, izgara = en_iyi
        lay = yerlesim(izgara)
        hl = list(harfler); rnd.shuffle(hl)
        while ''.join(hl) in izgara and len(set(hl)) > 1:
            rnd.shuffle(hl)
        bonus = sorted((w for w in self.sozluk.yazilabilen(harfler, 4, 99) if w not in izgara), key=lambda w: (len(w), w))
        return [''.join(hl), lay['w'], lay['h'], [[w, x, y, bool(v)] for w, x, y, v in lay['words']], bonus, tohum]

    def kaydet(self, r):
        self.say.update(g[0] for g in r[3]); self.harfset.add(anahtar(r[0]))


def kur(doc, sehir, kademeler=(1, 2, 0), yaz=print):
    """Kademe 1 ve 2 tek sayaç paylaşır (bir oyuncu 23 ilde kademe 1, 56 ilde kademe 2 oynar; tavan ikisinin
    toplamına uygulanır). Kademe 0'ı oyuncu yalnız 2 ilde görür: ayrı sayaç. Harf setleri her yerde tektir."""
    kural, puanlar = kurallar()
    sozluk = Sozluk(doc['dictionary'])
    rapor = Counter()
    yaygin = {w for w, n in Counter(w for v in sehir.values() for w in v).items() if n > 1}
    ortak_say, kolay_say, usta_say, harfset = Counter(), Counter(), Counter(), set()
    # yeniden kurulmayan kademelerin harf setleri de tekrar edilmesin
    for p, tiers in doc['levelTiers'].items():
        for t, lst in enumerate(tiers):
            if t not in kademeler:
                harfset.update(anahtar(r[0]) for r in lst)
    for p, tiers in doc['levelTiers'].items():  # yeni kademe: il başına kademe 2 kadar bölüm
        for t in sorted(kademeler):
            while len(tiers) <= t:
                tiers.append([[*r[:6], f'{p}.{len(tiers)}.{i}'] for i, r in enumerate(tiers[2])])
    for t in kademeler:
        bas = time.time()
        havuz = Havuz(doc['dictionary'], t, kural, puanlar)
        kur_ = Kurucu(sozluk, havuz, t, kolay_say if t == 0 else (ortak_say if t <= 2 else usta_say), harfset)
        gevsek = Havuz(doc['dictionary'], min(2, t + 1) if t < 2 else t, kural, puanlar)
        plakalar = sorted(doc['levelTiers'], key=int)
        plan = {}  # plaka → [(id, tohum)]
        for p in plakalar:
            lst = doc['levelTiers'][p][t]; k = len(lst)
            rnd = random.Random(f'sehir-{p}-{t}')
            tohumlar = sehirleri_dagit(sehir[p], k, t, rnd, yaygin)
            plan[p] = [(lst[i][6] if len(lst[i]) > 6 else f'{p}.{t}.{i}', tohumlar[i]) for i in range(k)]
        il_kullanilan = {p: set() for p in plakalar}
        yeni = {p: [None] * len(plan[p]) for p in plakalar}
        en_cok = max(len(v) for v in plan.values())
        for i in range(en_cok):  # sıra sıra: önce bütün illerin 1. bölümü (en kolay kelimeler ilk bölümlere)
            sira = [p for p in plakalar if i < len(plan[p])]
            random.Random(f'sira-{t}-{i}').shuffle(sira)
            for p in sira:
                lid, tohum = plan[p][i]
                k = len(plan[p])
                n, m, boy = hedef(t, i, k)
                n = min(EN_COK_HARF, max(n, len(tohum) + (1 if len(tohum) < 5 else 0)))
                rnd = random.Random(f'{lid}-kur')
                siniri = HEDEF[t]['izgara']
                m1 = max(3, m - 1); n1 = min(EN_COK_HARF, n + 1)
                denemeler = [(n, m, kur_.tavan, siniri), (n1, m, kur_.tavan, siniri), (n, m1, kur_.tavan, siniri),
                             (n1, m1, kur_.tavan, siniri), (n1, m, kur_.tavan + 2, (8, 9)), (n1, m1, kur_.tavan + 3, (8, 9)),
                             (n1, m1, kur_.tavan + 8, (8, 9))]
                r = None
                for j, (nn, mm, tv, sn) in enumerate(denemeler):
                    r = kur_.bolum(tohum, nn, mm, boy, il_kullanilan[p], rnd, sn, tv)
                    if r:
                        rapor[f'k{t} deneme{j}'] += 1
                        break
                if r is None:  # başka bir şehir kelimesiyle (kısadan uzuna), sonra bir üst kademenin kelime havuzuyla
                    for havuz2 in (kur_.havuz, gevsek):
                        kur_.havuz, asil = havuz2, kur_.havuz
                        kullanilan_t = {x[5] for x in yeni[p] if x}
                        for t2 in sorted(set(sehir[p]) - {tohum}, key=lambda w: (w in kullanilan_t, len(w), w)):
                            if len(t2) < 4 or len(t2) > EN_COK_HARF - 1:
                                continue
                            r = kur_.bolum(t2, min(EN_COK_HARF, max(n, len(t2) + 1)), m1, boy, il_kullanilan[p], rnd, (8, 9),
                                           kur_.tavan + 8)
                            if r:
                                break
                        kur_.havuz = asil
                        if r:
                            rapor[f'k{t} yedek{"-gevşek" if havuz2 is gevsek else ""}'] += 1
                            break
                if r is None:
                    eski = doc['levelTiers'][p][t][i]
                    rapor[f'k{t} eskisi kaldı'] += 1
                    yaz(f'  ! {lid} {tohum}: üretilemedi, eskisi kalıyor')
                    r = list(eski[:6])
                r.append(lid)
                kur_.kaydet(r)
                il_kullanilan[p].update(g[0] for g in r[3])
                yeni[p][i] = r
        for p in plakalar:
            doc['levelTiers'][p][t] = yeni[p]
        yaz(f'kademe {t}: {sum(len(v) for v in yeni.values())} bölüm, {time.time() - bas:.0f} sn · en sık: {kur_.say.most_common(6)} · '
            + ', '.join(f'{a}={b}' for a, b in sorted(rapor.items()) if a.startswith(f'k{t}')))
    return rapor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('girdi'); ap.add_argument('cikti'); ap.add_argument('--sehir', required=True)
    ap.add_argument('--kademe', default='1,2,0')
    a = ap.parse_args()
    doc = json.load(open(a.girdi, encoding='utf-8'))
    sehir = json.load(open(a.sehir, encoding='utf-8'))
    kur(doc, sehir, [int(x) for x in a.kademe.split(',')])
    open(a.cikti, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(f'→ {a.cikti}')


if __name__ == '__main__':
    main()
