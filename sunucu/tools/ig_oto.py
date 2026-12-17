"""Instagram otomasyonu (nabız her 10 dakikada çağırır).

1) Yorum cevapları — kullanıcının bir kez onayladığı şablonlarla (11.12.2026):
   * Günün Sorusu gönderisi: doğru cevap → tebrik (ilk bilene özel), çok yakın → "yazımına bak",
     yanlış tahmin → ipucu (yalnızca cevap story'si çıkana kadar), diğer yorum → teşekkür.
   * BUL BAKALIM Reels serisi ("🎯 BUL BAKALIM #N"): doğruya ✅ (cevabı söylemeden), yanlış tahmine ipucu (24 saat).
   * Diğer gönderi/Reels: dönüşümlü teşekkür.
   Her kişiye bir gönderide en fazla bir cevap; bağlantı içeren yorumlara ve kendi yorumlarımıza cevap yok;
   son 3 günün gönderileri; tur başına en fazla 25 cevap.
2) Haftanın şampiyonları story'si — pazartesi 09:00'da önizleme Telegram'a, 09:30'da paylaşılır.
   Son 7 günün Günün Sorusu + BUL BAKALIM yorumlarında en çok doğru bilen ilk 3 kişi.
Aç/kapat: /otomasyon ac|kapat ig_yorum · ig_sampiyon  (/var/lib/harfingo-icerik/otomasyon.json)
"""
import difflib, glob, json, os, random, re, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import ig_kosul
import instagram

TR = timezone(timedelta(hours=3))
DURUM = Path('/var/lib/harfingo/ig_oto.json')
OTO = Path('/var/lib/harfingo-icerik/otomasyon.json')
MEDYA = Path('/var/lib/harfingo-ig')          # Caddy /ig/* olarak herkese açık sunar (Instagram buradan çeker)
ALAN = os.environ.get('HARFINGO_DOMAIN', '49-12-226-254.sslip.io')
REPO = Path('/opt/harfingo/repo')
VARLIK = REPO / 'sunucu' / 'varlik'

S_ILK = '🥇 İlk doğru cevap senden geldi @{u}! Tebrikler 🎉 Yarın sabah 09:00 story\'sinde adın olacak 👀'
S_DOGRU = ['✅ Doğru! Tebrikler @{u} 🎉 Bir arkadaşını etiketle, bakalım o bilecek mi 😏', '✅ Bildin @{u}! Az kişi bulabildi 👏', '✅ Harikasın @{u}! Yarın 21:00\'de yeni soru var 🧩']
S_YAKIN = '😮 Çok yaklaştın @{u}! Yazımına bir daha bak 👀'
S_YANLIS = ['🙈 Bu değil @{u}. İpucu: {ipucu}. Bir daha dene!', '❌ Maalesef değil @{u}, ama pes etmek yok! İpucu: {ipucu}']
S_SORU_DIGER = '🙌 Teşekkürler @{u}! Tahminini yazmayı unutma 😉'
S_BB_ILK = '🥇 İlk bilen sensin @{u}! Cevabı söyleme, başkaları da bulsun 🤫 Yarın sabah story\'de adın olacak 👀'
S_BB_DOGRU = ['✅ Doğru @{u}! Cevabı söyleme ama bir arkadaşını etiketle, o bulabilecek mi 😏', '✅ Bildin @{u}! Çözüm bir sonraki bölümde 👀', '✅ Helal @{u}! Bir sonraki bölümü kaçırma 🎯']
S_BB_YANLIS = ['🙈 Değil @{u}. İpucu: {ipucu}', '❌ Yaklaşamadın @{u} 😅 İpucu: {ipucu}']
S_SERI = '🔥 @{u} {n} gündür üst üste bildin! Durdurulamıyorsun 🏆 Haftanın şampiyonu sen olabilirsin 👀'
S_ST_ILK = '🥇 Story sorusunu ilk bilen sensin @{u}! Yarın sabah story\'de adın olacak 👀'
S_ST_DOGRU = ['✅ Story sorusunu bildin @{u}! 🎉 Cevap yarın sabah 09:00\'da', '✅ Helal @{u}, story sorusu da tamam! 🧠']
# Katılım şartı (15.12.2026+): doğru ama arkadaş etiketi yok → geçersiz, etiketlemesi hatırlatılır
S_ETIKET = '✅ Doğru @{u}! Ama geçerli sayılması için yorumda bir arkadaşını etiketlemelisin 👥 Takip, beğeni ve gönderiyi bir arkadaşına göndermeyi de unutma 😉'
S_BB_ETIKET = '✅ Bildin @{u}, cevabı söyleme 🤫 Geçerli sayılması için bir arkadaşını etiketle 👥 Takip + beğeni + arkadaşına gönder şartlarını da unutma 😉'
S_GENEL = ['🔥 Teşekkürler @{u}! Yeni bulmacalar için takipte kal 👀', '🙌 Süpersin @{u}! Her gün 21:00\'de yeni soru var 🧩',
           '😄 @{u} bir sonrakinde de bekleriz!']


def acik(ad):
    try:
        return json.loads(OTO.read_text(encoding='utf-8')).get(ad, True)
    except (OSError, ValueError):
        return True


def _durum():
    try:
        return json.loads(DURUM.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _kaydet(d):
    DURUM.parent.mkdir(parents=True, exist_ok=True)
    d['cevaplanan'] = d.get('cevaplanan', [])[-3000:]
    d['kisi'] = d.get('kisi', [])[-3000:]
    tmp = DURUM.with_suffix('.tmp'); tmp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); tmp.replace(DURUM)


def sorular():
    """Günün Sorusu no → (cevap, ipucu) — depodaki gun*/gun.json dosyalarından."""
    out = {}
    for f in glob.glob(str(REPO / 'gun*' / 'gun.json')):
        try:
            g = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for k, v in g.items():
            if not isinstance(v, dict) or not v.get('no') or not v.get('answer'):
                continue
            ipucu = v.get('hint') or f'{len(v["answer"].replace(" ", ""))} harf'
            if k == 'post2':
                out[int(v['no'])] = (v['answer'], ipucu)
            elif str(v.get('kind', '')).startswith('bb_'):
                out[('bb', int(v['no']))] = (v['answer'], ipucu)
    for f in glob.glob(str(REPO / 'hikaye' / 'sifir-*' / 'bolum.json')):   # Sıfırıncı Hat bölümleri
        try:
            v = json.load(open(f, encoding='utf-8'))
            out[('sh', int(v['no']))] = (v['kelime'], f"{len(v['kelime'])} harf")
        except Exception:
            continue
    return out


def story_cevabi(tarih):
    """O günün (TR) story sorusunun (hardstory) cevabı — instagram/gunler/<tarih>.txt planından. Yoksa None."""
    try:
        plan = (REPO / 'instagram' / 'gunler' / f'{tarih.isoformat()}.txt').read_text(encoding='utf-8')
    except OSError:
        return None
    for m in re.finditer(r'\|\s*story\s*\|\s*(gun\d+)/(\w+)\.(?:jpg|png)', plan):
        try:
            v = json.load(open(REPO / m.group(1) / 'gun.json', encoding='utf-8')).get(m.group(2))
        except Exception:
            continue
        if isinstance(v, dict) and v.get('kind') == 'hardstory' and v.get('answer'):
            return v['answer']
    return None


def soru_anahtari(caption):
    """Açıklamanın ilk satırından soru: Günün Sorusu → N, BUL BAKALIM bölümü → ('bb', N)."""
    m = re.search(r'GÜNÜN SORUSU · (\d+)', caption or '')
    if m:
        return int(m.group(1))
    m = re.search(r'BUL BAKALIM #(\d+)', caption or '')
    if m:
        return ('bb', int(m.group(1)))
    m = re.search(r'SIFIRINCI HAT · BÖLÜM (\d+)', caption or '')
    return ('sh', int(m.group(1))) if m else None


HIKAYE_SONUC = Path('/var/lib/harfingo/hikaye-sonuc.json')


def hikaye_turu(gonderiler):
    """Sıfırıncı Hat bölümlerinin yorumlarını sayar: SOL/SAĞ oyu (kişi başına son oy) ve doğru cevabı ilk yazan 3 kişi.
    Sonuç /var/lib/harfingo/hikaye-sonuc.json'a yazılır (anahtarlı /v1/hikaye-sonuc ile okunur; bir sonraki bölümü bu yazar)."""
    soru = sorular(); simdi = datetime.now(timezone.utc)
    try:
        sonuc = json.loads(HIKAYE_SONUC.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        sonuc = {}
    for g in gonderiler:
        a = soru_anahtari(g.get('caption'))
        if not (isinstance(a, tuple) and a[0] == 'sh') or a not in soru:
            continue
        try:
            z = _zaman(g['timestamp'])
        except Exception:
            continue
        if simdi - z > timedelta(days=4):
            continue
        hedef = instagram.sade(soru[a][0])
        yz = sorted(instagram.yorumlar(g['id']), key=lambda y: y.get('timestamp', ''))
        oy, dogru = {}, []
        for y in yz:
            u = (y.get('username') or '').strip(); metin = y.get('text') or ''
            if not u or u.lower() == 'harfingo':
                continue
            kelimeler = re.findall(r'[a-z]+', metin.replace('İ', 'i').replace('I', 'ı').lower()
                                   .translate(str.maketrans('ıışğüöç', 'iisguoc')))
            sol, sag = 'sol' in kelimeler, 'sag' in kelimeler
            if sol != sag:
                oy[u.lower()] = 'sol' if sol else 'sag'
        kural = ig_kosul.kural_var(z)   # katılım şartı (arkadaş etiketi) — yorum cevaplarıyla aynı kural
        gecerli = ig_kosul.gecerli_zamanlar(yz, lambda t: bool(hedef) and hedef in instagram.sade(t), kural, 'harfingo')
        dogru = [u for u, _ in sorted(gecerli.items(), key=lambda x: x[1])]
        sonuc[str(a[1])] = {'medya': g['id'], 'paylasim': g['timestamp'], 'yorum': len(yz),
                            'sol': sum(1 for v in oy.values() if v == 'sol'), 'sag': sum(1 for v in oy.values() if v == 'sag'),
                            'dogru': len(dogru), 'ilk3': dogru[:3], 'guncel': simdi.isoformat(timespec='seconds'),
                            'begeni': g.get('like_count'), 'izlenme': g.get('views')}
    tmp = HIKAYE_SONUC.with_suffix('.tmp'); tmp.write_text(json.dumps(sonuc, ensure_ascii=False), encoding='utf-8')
    tmp.replace(HIKAYE_SONUC)
    try:
        import shutil; shutil.chown(HIKAYE_SONUC, group='harfingo'); os.chmod(HIKAYE_SONUC, 0o640)
    except Exception:
        pass
    return sonuc


def _zaman(s):
    return datetime.fromisoformat(s.replace('+0000', '+00:00'))


def _cevap_story_cikti_mi(paylasim):
    """Cevap ertesi sabah 09:00 story'sinde açıklanır."""
    yerel = paylasim.astimezone(TR)
    acik_t = (yerel + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    return datetime.now(TR) >= acik_t


def _tahmin_mi(metin):
    m = re.sub(r'[^\w\s]', ' ', metin).split()
    return 0 < len(m) <= 3 and all(w.isalpha() for w in m)


def _secim(liste, anahtar):
    return liste[abs(hash(anahtar)) % len(liste)]


def _seri_guncelle(d, u, gun):
    """Kullanıcının üst üste doğru bildiği gün sayısı (gönderinin TR tarihine göre). Aynı gün birden çok doğru tek sayılır."""
    sr = d.setdefault('seri', {}); k = sr.get(u, {})
    son = k.get('son')
    if son and son >= gun.isoformat():   # aynı gün ya da eski bir gönderiye geç gelen cevap: seri değişmez
        return k.get('n', 1)
    n = k.get('n', 0) + 1 if son == (gun - timedelta(days=1)).isoformat() else 1
    sr[u] = {'son': gun.isoformat(), 'n': n}
    return n


def yorum_turu(gonderiler, tg=print, en_fazla=25):
    """Son 3 günün gönderilerine gelen yeni yorumları şablonla cevaplar. Gönderilen cevap sayısını döndürür."""
    if not acik('ig_yorum') or not instagram.hazir():
        return 0, []
    d = _durum(); cevaplanan = set(d.get('cevaplanan', [])); kisi = set(d.get('kisi', []))
    ben = (d.get('ben') or instagram.hesap().get('username') or 'harfingo').lower(); d['ben'] = ben
    soru = sorular(); n = 0; ozet = []
    simdi = datetime.now(timezone.utc)
    for g in gonderiler:
        if n >= en_fazla:
            break
        try:
            z = _zaman(g['timestamp'])
        except Exception:
            continue
        if simdi - z > timedelta(days=3) or not g.get('comments_count'):
            continue
        anahtar_s = soru_anahtari(g.get('caption'))
        cevap = soru.get(anahtar_s) if anahtar_s is not None else None
        seri = isinstance(anahtar_s, tuple)
        yz = sorted(instagram.yorumlar(g['id']), key=lambda y: y.get('timestamp', ''))
        hedef = instagram.sade(cevap[0]) if cevap else ''
        kural = ig_kosul.kural_var(z)
        gecerli = ig_kosul.gecerli_zamanlar(yz, lambda t: bool(hedef) and hedef in instagram.sade(t), kural, ben)
        ilk_kisi = min(gecerli, key=gecerli.get) if gecerli else None
        for y in yz:
            if n >= en_fazla:
                break
            u = (y.get('username') or '').strip(); metin = y.get('text') or ''
            anahtar = f'{g["id"]}:{u.lower()}'
            if y['id'] in cevaplanan or not u or u.lower() == ben or anahtar in kisi:
                continue
            if 'http' in metin.lower() or 'www.' in metin.lower():
                cevaplanan.add(y['id']); continue
            st = story_cevabi(z.astimezone(TR).date()) if seri else None
            st_h = instagram.sade(st) if st else ''
            gecerli_mi = not kural or any(ig_kosul.etiketli(x.get('text'), u) for x in yz if (x.get('username') or '').lower() == u.lower())
            if cevap and st_h and st_h in instagram.sade(metin) and not (hedef and hedef in instagram.sade(metin)):
                if not gecerli_mi:
                    mesaj = S_BB_ETIKET
                else:
                    gun_s = z.astimezone(TR).date().isoformat(); sti = d.setdefault('st_ilk', {})
                    _seri_guncelle(d, u.lower(), z.astimezone(TR).date())
                    if gun_s not in sti:
                        sti[gun_s] = u.lower(); mesaj = S_ST_ILK
                    else:
                        mesaj = _secim(S_ST_DOGRU, y['id'])
            elif cevap:
                s = instagram.sade(metin)
                if hedef and hedef in s and not gecerli_mi:
                    mesaj = S_BB_ETIKET if seri else S_ETIKET
                elif hedef and hedef in s:
                    n_seri = _seri_guncelle(d, u.lower(), z.astimezone(TR).date())
                    ilk_mi = u.lower() == ilk_kisi
                    if not ilk_mi and n_seri >= 3:
                        mesaj = S_SERI.replace('{n}', str(n_seri))
                    elif seri:
                        mesaj = S_BB_ILK if ilk_mi else _secim(S_BB_DOGRU, y['id'])
                    else:
                        mesaj = S_ILK if ilk_mi else _secim(S_DOGRU, y['id'])
                elif _tahmin_mi(metin):
                    # ipucu yalnızca cevap açıklanana kadar: soru → ertesi sabah 09:00, seri bölümü → 24 saat
                    if (simdi - z > timedelta(hours=24)) if seri else _cevap_story_cikti_mi(z):
                        cevaplanan.add(y['id']); continue
                    yakin = difflib.SequenceMatcher(None, s, hedef).ratio() >= 0.75
                    mesaj = S_YAKIN if yakin else _secim(S_BB_YANLIS if seri else S_YANLIS, y['id'])
                else:
                    mesaj = S_SORU_DIGER
            else:
                mesaj = _secim(S_GENEL, y['id'])
            mesaj = mesaj.format(u=u, ipucu=cevap[1] if cevap else '')
            try:
                instagram.yorum_cevapla(y['id'], mesaj)
            except Exception as e:
                print('ig cevap:', e, flush=True)
                if '#4' in str(e) or 'limit' in str(e).lower():
                    break
                cevaplanan.add(y['id']); continue
            cevaplanan.add(y['id']); kisi.add(anahtar); n += 1
            ozet.append(f'@{u}: {metin[:40]} → {mesaj[:2]}')
            time.sleep(3)
    d['cevaplanan'] = list(cevaplanan); d['kisi'] = list(kisi); _kaydet(d)
    return n, ozet


# ---------------- haftanın şampiyonları ----------------
def _gecerli(g, hedef, yz=None, ben='harfingo'):
    """{kullanıcı: geçerli doğru zamanı} — 15.12.2026'dan sonraki gönderilerde arkadaş etiketi şartıyla (ig_kosul)."""
    yz = instagram.yorumlar(g['id']) if yz is None else yz
    try:
        kural = ig_kosul.kural_var(_zaman(g['timestamp']))
    except Exception:
        kural = True
    return ig_kosul.gecerli_zamanlar(yz, lambda t: bool(hedef) and hedef in instagram.sade(t), kural, ben)


def _ilk_dogru(g, hedef, ben='harfingo'):
    """Bir gönderide ilk geçerli doğru cevabı veren kullanıcı."""
    v = _gecerli(g, hedef, ben=ben)
    return min(v, key=v.get) if v else None


def sampiyonlar(gonderiler):
    """Son 7 gün: her doğru cevap 1 puan, ilk bilen +2 puan. [(kullanıcı, puan, doğru sayısı)] ilk 3."""
    soru = sorular(); say = {}; ilk = {}; bonus = {}
    simdi = datetime.now(timezone.utc)
    for g in gonderiler:
        anahtar_s = soru_anahtari(g.get('caption'))
        if anahtar_s is None or anahtar_s not in soru:
            continue
        try:
            z = _zaman(g['timestamp'])
        except Exception:
            continue
        if simdi - z > timedelta(days=7, hours=12):
            continue
        hedef = instagram.sade(soru[anahtar_s][0])
        st = story_cevabi(z.astimezone(TR).date()) if isinstance(anahtar_s, tuple) else None
        st_h = instagram.sade(st) if st else ''
        yz = instagram.yorumlar(g['id'])
        ana = _gecerli(g, hedef, yz)
        for u, ts in ana.items():
            say.setdefault(u, set()).add(g['id'])
            ilk[u] = min(ilk.get(u, '9'), ts)
        if ana:
            birinci = min(ana, key=ana.get); bonus[birinci] = bonus.get(birinci, 0) + 2
        if st_h:   # story sorusu (günde bir kez sayılır); ana cevabı da yazan kişide yalnız ana cevap sayılır
            for u, ts in _gecerli(g, st_h, yz).items():
                if u in ana:
                    continue
                say.setdefault(u, set()).add('st:' + z.astimezone(TR).date().isoformat())
                ilk[u] = min(ilk.get(u, '9'), ts)
    for gun_s, u in _durum().get('st_ilk', {}).items():
        if u in say and (simdi.astimezone(TR).date() - datetime.fromisoformat(gun_s).date()).days <= 7:
            bonus[u] = bonus.get(u, 0) + 2
    puan = {u: len(say[u]) + bonus.get(u, 0) for u in say}
    sira = sorted(say, key=lambda u: (-puan[u], -len(say[u]), ilk[u]))[:3]
    return [(u, puan[u], len(say[u])) for u in sira]


# ---------------- sabah story'si: dünün ilk bilenleri ----------------
def ilk_bilenler(gonderiler, gun, istatistik=None):
    """gun (TR tarihi) içinde paylaşılan soru ve BUL BAKALIM gönderilerinin ilk doğru bilenleri.
    [(etiket, kullanıcı)] — önce BUL BAKALIM bölümleri, sonra Günün Sorusu; en fazla 3.
    istatistik sözlüğü verilirse 'deneyen' ve 'bilen' (farklı kişi sayısı) doldurulur."""
    soru = sorular(); bb, gs = [], []
    deneyen, bilen = set(), set()
    for g in gonderiler:
        anahtar_s = soru_anahtari(g.get('caption'))
        if anahtar_s is None or anahtar_s not in soru:
            continue
        try:
            if _zaman(g['timestamp']).astimezone(TR).date() != gun:
                continue
        except Exception:
            continue
        hedef = instagram.sade(soru[anahtar_s][0])
        for y in instagram.yorumlar(g['id']):
            k = (y.get('username') or '').lower()
            if not k or k == 'harfingo':
                continue
            if hedef in instagram.sade(y.get('text', '')):
                bilen.add(k); deneyen.add(k)
            elif _tahmin_mi(y.get('text') or ''):
                deneyen.add(k)
        u = _ilk_dogru(g, hedef)
        if istatistik is not None:
            istatistik.update(deneyen=len(deneyen), bilen=len(bilen))
        if not u:
            continue
        if isinstance(anahtar_s, tuple):
            bb.append((anahtar_s[1], f'BUL BAKALIM #{anahtar_s[1]}', u))
        else:
            gs.append((anahtar_s, f'Günün Sorusu {anahtar_s}', u))
    sti = _durum().get('st_ilk', {}).get(gun.isoformat())
    st = [('Story sorusu', sti)] if sti else []
    return ([(e, u) for _, e, u in sorted(bb)] + st + [(e, u) for _, e, u in sorted(gs)])[:3]


def ilk_bilen_bandi(yol, liste, sonraki='Yeni soru bu akşam 21:00’de', bilen=0):
    """'Dünün cevapları' story görseline (1080x1920) ilk bilenler bandını çizer (yerinde).
    Son cevap yazısı ile alttaki test şeridi arasını yeniden düzenler: üstte ilk bilenler bandı,
    altında daha ince sarı "sonraki soru" düğmesi. Yer yetmezse hiçbir şeye dokunmaz. Çizdiyse True."""
    from PIL import Image, ImageDraw, ImageFont
    if not liste:
        return False
    im = Image.open(yol).convert('RGB')
    W, H = im.size
    if (W, H) != (1080, 1920):
        return False
    px = im.load()
    alt = None  # sarı düğmenin üst kenarı (≈1530)
    for y in range(1480, 1700):
        r, g, b = px[W // 2, y]
        if r > 220 and 160 < g < 200 and b < 90:
            alt = y; break
    if alt is None:
        return False
    ust = 300  # üstteki son beyaz yazı satırı
    for y in range(alt - 12, 300, -1):
        if any(min(px[x, y]) > 200 for x in range(100, W - 100, 3)):
            ust = y; break
    bas, son = ust + 22, alt + 132          # düzenlenecek bölge (sarı düğme dahil, test şeridinden önce)
    DUGME, ARA, BASLIK, SATIR = 72, 18, 44, 48
    sigan = (son - bas - DUGME - ARA - BASLIK - 16) // SATIR
    liste = liste[:max(0, min(3, sigan))]
    if not liste:
        return False
    for y in range(bas, son):               # bölgeyi zemin rengiyle temizle (gradyan korunur)
        c = px[12, y]
        for x in range(W):
            px[x, y] = c
    f = lambda s, b=True: ImageFont.truetype(str(VARLIK / ('Poppins-Bold.ttf' if b else 'Poppins-Medium.ttf')), s)
    d = ImageDraw.Draw(im, 'RGBA')
    h = BASLIK + len(liste) * SATIR + 16
    toplam = h + ARA + DUGME
    y0 = bas + (son - bas - toplam) // 2
    d.rounded_rectangle([110, y0, W - 110, y0 + h], 34, fill=(255, 255, 255, 26), outline=(242, 182, 50), width=3)
    baslik = 'DÜNÜN İLK BİLENLERİ' if len(liste) > 1 else 'DÜNÜN İLK BİLENİ'
    if bilen >= 3:
        baslik += f'  ·  {bilen} KİŞİ BİLDİ'
    d.text((W / 2, y0 + 26), baslik, font=f(26), fill=(255, 215, 106), anchor='mm')
    for i, (etiket, u) in enumerate(liste):
        cy = y0 + BASLIK + i * SATIR + SATIR // 2
        metin = f'{etiket}: @{u}'
        sz = 34
        while d.textlength(metin, font=f(sz)) > 700 and sz > 20:
            sz -= 2
        tw = d.textlength(metin, font=f(sz)); x = (W - tw) / 2 + 24
        d.ellipse([x - 50, cy - 19, x - 12, cy + 19], fill=(242, 182, 50))
        d.text((x - 31, cy + 1), '1', font=f(24), fill=(22, 38, 74), anchor='mm')
        d.text((x, cy), metin, font=f(sz), fill=(255, 255, 255), anchor='lm')
    yb = y0 + h + ARA
    ss = 38
    while d.textlength(sonraki, font=f(ss)) > 700 and ss > 24:
        ss -= 2
    d.rounded_rectangle([170, yb, W - 170, yb + DUGME], DUGME // 2, fill=(242, 182, 50))
    d.text((W / 2, yb + DUGME / 2 + 1), sonraki, font=f(ss), fill=(22, 38, 74), anchor='mm')
    im.save(yol, quality=92)
    return True


def sampiyon_gorseli(liste, yol):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1920
    f = lambda s, b=True: ImageFont.truetype(str(VARLIK / ('Poppins-Bold.ttf' if b else 'Poppins-Medium.ttf')), s)
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=(int(15 + 8 * t), int(43 + 21 * t), int(91 + 36 * t)))
    def orta(y, s, size, fill, bold=True):
        w = d.textlength(s, font=f(size, bold)); d.text(((W - w) / 2, y), s, font=f(size, bold), fill=fill)
    GOLD, INK = (242, 182, 50), (22, 38, 74)
    w = d.textlength('HAFTANIN ŞAMPİYONLARI', font=f(40)) + 80
    d.rounded_rectangle([(W - w) / 2, 150, (W + w) / 2, 230], 40, fill=(240, 108, 60))
    orta(163, 'HAFTANIN ŞAMPİYONLARI', 40, (255, 255, 255))
    orta(290, 'Bulmaca Ustaları', 96, (255, 215, 106))
    orta(420, 'Bu hafta en çok doğru bilenler', 44, (255, 255, 255), False)
    renk = [(242, 182, 50), (200, 208, 222), (205, 127, 50)]
    y = 600
    for i, (u, k, dg) in enumerate(liste):
        h = 220 if i == 0 else 180
        d.rounded_rectangle([90, y, W - 90, y + h], 44, fill=(255, 255, 255, 40) if False else (36, 70, 128))
        r = 62 if i == 0 else 52; cx, cy = 200, y + h / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=renk[i])
        ww = d.textlength(str(i + 1), font=f(70 if i == 0 else 58)); d.text((cx - ww / 2, cy - (52 if i == 0 else 42)), str(i + 1), font=f(70 if i == 0 else 58), fill=INK)
        ad = '@' + u
        sz = 64 if i == 0 else 54
        while d.textlength(ad, font=f(sz)) > 620 and sz > 34:
            sz -= 2
        d.text((300, cy - 2), ad, font=f(sz), fill=(255, 255, 255), anchor='ls')
        d.text((300, cy + 16), f'{k} puan · {dg} doğru', font=f(40, False), fill=(174, 189, 219), anchor='lt')
        y += h + 40
    orta(1480, 'Sen de bu listeye gir!', 58, (255, 255, 255))
    orta(1565, 'Her gün 21:00\'de yeni soru', 44, GOLD, False)
    try:
        logo = Image.open(VARLIK / 'logo.png').convert('RGBA').resize((90, 90))
        im.paste(logo, (W // 2 - 170, 1720), logo)
    except OSError:
        pass
    d.text((W // 2 - 60, 1738), '@harfingo', font=f(44), fill=(255, 255, 255))
    MEDYA.mkdir(parents=True, exist_ok=True); os.chmod(MEDYA, 0o755)
    im.save(yol, quality=92); os.chmod(yol, 0o644)
    return yol


def sampiyon_turu(gonderiler, tg_foto, tg):
    """Pazartesi 09:00 önizleme, 09:30 paylaşım (TR). Her hafta bir kez."""
    if not acik('ig_sampiyon') or not instagram.hazir():
        return
    simdi = datetime.now(TR)
    if simdi.weekday() != 0 or simdi.hour < 9:
        return
    hafta = simdi.strftime('%G-%V'); d = _durum(); s = d.get('sampiyon', {})
    if s.get('hafta') != hafta:
        liste = sampiyonlar(gonderiler)
        s = {'hafta': hafta, 'liste': liste, 'paylasildi': False}
        if not liste:
            s['paylasildi'] = True
            tg('🏆 Haftanın şampiyonu: bu hafta soruları doğru bilen olmadı, story paylaşılmayacak.')
        else:
            ad = f'sampiyon-{hafta}-{random.randrange(10**6):06d}.jpg'
            sampiyon_gorseli(liste, MEDYA / ad); s['dosya'] = ad
            tg_foto(MEDYA / ad, '🏆 Haftanın şampiyonları story\'si 09:30\'da paylaşılacak:\n'
                    + '\n'.join(f'{i + 1}. @{u} ({k} puan, {dg} doğru)' for i, (u, k, dg) in enumerate(liste))
                    + '\n\n🎁 Altın ödülü için önce şartları kontrol et (Instagram göstermediği için otomatik bakılamıyor):\n'
                    + '\n'.join(f'• instagram.com/{u} → @harfingo\'yu takip ediyor mu, haftanın soru gönderilerini beğenmiş mi'
                                 for u, _, _ in liste)
                    + '\nSağlayana /kod 100 1 7 ile kod üret ve Instagram DM\'den gönder.'
                    + '\n\nİstemezsen: /otomasyon kapat ig_sampiyon')
        d['sampiyon'] = s; _kaydet(d)
        return
    if not s.get('paylasildi') and (simdi.hour, simdi.minute) >= (9, 30) and s.get('dosya'):
        s['paylasildi'] = True; d['sampiyon'] = s; _kaydet(d)  # hata olursa tekrar denemesin (çift paylaşım riski)
        try:
            mid = instagram.story_paylas(f'https://{ALAN}/ig/{s["dosya"]}')
            tg(f'🏆 Şampiyonlar story\'si paylaşıldı ({", ".join("@" + x[0] for x in s["liste"])}).')
            print('ig sampiyon story', mid, flush=True)
        except Exception as e:
            tg(f'⚠️ Şampiyonlar story\'si paylaşılamadı: {str(e)[:200]}')

# ---------------- Akşam Yarışı story'si (her akşam 21:20 sonrası) ----------------
# Şablon kullanıcı onayına bağlıdır: instagram/yaris-story.json {"onay": true}. Onay yokken yalnızca Telegram'a önizleme gider.
# En az YARIS_EN_AZ kişi bitirmediyse paylaşılmaz. Kapatma: /otomasyon kapat ig_yaris
YARIS_EN_AZ = 3


def _ad_kisa(ad):
    ad = (ad or 'Oyuncu').strip().split()[0] if (ad or '').strip() else 'Oyuncu'
    ad = ad[:14]
    if not (ad.isupper() or ad.islower()):
        return ad
    bas = {'i': 'İ', 'ı': 'I'}.get(ad[0], ad[0].upper())
    return bas + ad[1:].replace('I', 'ı').replace('İ', 'i').lower()


def yaris_gorseli(ilk, katilan, biten, gun, yol):
    """ilk: [(ad, il_adi, sure_sn)] en çok 3."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1920
    f = lambda s, b=True: ImageFont.truetype(str(VARLIK / ('Poppins-Bold.ttf' if b else 'Poppins-Medium.ttf')), s)
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=(int(18 + 10 * t), int(28 + 18 * t), int(68 + 40 * t)))
    def orta(y, s, size, fill, bold=True):
        w = d.textlength(s, font=f(size, bold)); d.text(((W - w) / 2, y), s, font=f(size, bold), fill=fill)
    GOLD, INK, KIRMIZI = (242, 182, 50), (22, 38, 74), (214, 54, 48)
    ay = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
    g = datetime.strptime(gun, '%Y-%m-%d')
    rozet = f'🏁 AKŞAM YARIŞI · {g.day} {ay[g.month - 1].upper()}'.replace('🏁 ', '')
    w = d.textlength(rozet, font=f(40)) + 80
    d.rounded_rectangle([(W - w) / 2, 150, (W + w) / 2, 230], 40, fill=KIRMIZI)
    orta(163, rozet, 40, (255, 255, 255))
    orta(290, 'Bu akşamın', 70, (255, 255, 255), False)
    orta(370, 'en hızlıları', 104, (255, 215, 106))
    orta(520, f'{katilan} kişi aynı bulmacada yarıştı', 44, (190, 204, 230), False)
    renk = [(242, 182, 50), (200, 208, 222), (205, 127, 50)]
    y = 660
    for i, (ad, il, sure) in enumerate(ilk[:3]):
        h = 230 if i == 0 else 185
        d.rounded_rectangle([90, y, W - 90, y + h], 44, fill=(40, 62, 120))
        r = 64 if i == 0 else 52; cx, cy = 200, y + h / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=renk[i])
        d.text((cx, cy + 2), str(i + 1), font=f(70 if i == 0 else 58), fill=INK, anchor='mm')
        sz = 66 if i == 0 else 56
        while d.textlength(ad, font=f(sz)) > 420 and sz > 34:
            sz -= 2
        d.text((300, cy - 10), ad, font=f(sz), fill=(255, 255, 255), anchor='ls')
        d.text((300, cy + 22), il or ' ', font=f(40, False), fill=(174, 189, 219), anchor='lt')
        dk, sn = int(sure // 60), int(round(sure % 60))
        zs = f'{dk}:{sn:02d}'
        d.text((W - 130, cy), zs, font=f(64 if i == 0 else 54), fill=GOLD, anchor='rm')
        y += h + 36
    orta(1440, 'Sen de yarış!', 64, (255, 255, 255))
    orta(1530, 'Her akşam 21:00\'de Harfingo\'da', 44, GOLD, False)
    try:
        logo = Image.open(VARLIK / 'logo.png').convert('RGBA').resize((90, 90))
        im.paste(logo, (W // 2 - 170, 1720), logo)
    except OSError:
        pass
    d.text((W // 2 - 60, 1738), '@harfingo', font=f(44), fill=(255, 255, 255))
    MEDYA.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(MEDYA, 0o755)
    except OSError:
        pass
    im.save(yol, quality=92)
    try:
        os.chmod(yol, 0o644)
    except OSError:
        pass
    return yol


def yaris_onayli():
    try:
        return json.loads((REPO / 'instagram' / 'yaris-story.json').read_text(encoding='utf-8')).get('onay') is True
    except (OSError, ValueError):
        return False


def yaris_turu(tg_foto, tg):
    """21:20 sonrası (yarış sonuçlanınca) günde bir kez: story görseli → onaylıysa paylaş, değilse önizleme."""
    simdi = datetime.now(TR)
    if (simdi.hour, simdi.minute) < (21, 22) or not acik('ig_yaris'):
        return
    gun = simdi.date().isoformat(); d = _durum(); y = d.get('yaris', {})
    if y.get('gun') == gun:
        return
    import sqlite3
    yol = Path('/var/lib/harfingo/yaris.db')
    if not yol.exists():
        return
    c = sqlite3.connect(f'file:{yol}?mode=ro', uri=True, timeout=5)
    try:
        if not c.execute('SELECT 1 FROM bitti WHERE gun = ?', (gun,)).fetchone():
            return   # sonuç henüz kesinleşmedi (harfingo-pushla 21:20'den sonra yazar)
        katilan = c.execute('SELECT COUNT(*) FROM katilim WHERE gun = ?', (gun,)).fetchone()[0]
        r = c.execute('SELECT ad, il, sure FROM katilim WHERE gun = ? AND sure IS NOT NULL ORDER BY sure LIMIT 3', (gun,)).fetchall()
        biten = c.execute('SELECT COUNT(*) FROM katilim WHERE gun = ? AND sure IS NOT NULL', (gun,)).fetchone()[0]
    finally:
        c.close()
    d['yaris'] = {'gun': gun}; _kaydet(d)
    if biten < YARIS_EN_AZ:
        return tg(f'🏁 Akşam Yarışı story\'si: {biten} kişi bitirdi (en az {YARIS_EN_AZ} gerekli), bu akşam paylaşılmadı.')
    iller = json.loads((REPO / 'sunucu' / 'tools' / 'iller.json').read_text(encoding='utf-8'))
    try:
        import sys
        sys.path.insert(0, str(REPO / 'sunucu' / 'api'))
        from isim_filtre import temiz_ad
    except Exception:
        temiz_ad = lambda x: x
    ilk = [(_ad_kisa(temiz_ad(a or '')), iller.get(str(il), ''), su) for a, il, su in r]
    ad = f'yaris-{gun}-{random.randrange(10**6):06d}.jpg'
    yaris_gorseli(ilk, katilan, biten, gun, MEDYA / ad)
    if not yaris_onayli() or not instagram.hazir():
        return tg_foto(MEDYA / ad, '🏁 Akşam Yarışı story önizlemesi (paylaşılmadı: şablon henüz onaylı değil ya da Instagram hazır değil).')
    try:
        instagram.story_paylas(f'https://{ALAN}/ig/{ad}')
        tg_foto(MEDYA / ad, f'🏁 Akşam Yarışı story\'si paylaşıldı ({katilan} kişi yarıştı).\nİstemezsen: Sistem → Otomasyonlar → ig_yaris')
    except Exception as e:
        tg(f'⚠️ Akşam Yarışı story\'si paylaşılamadı: {str(e)[:200]}')



# ---------------- Akşam Yarışı duyuru story'si (her gün 19:00) ----------------
# Şablon kullanıcı onayına bağlı: instagram/yaris-duyuru.json {"onay": true, "baslangic": "YYYY-MM-DD"}.
# Varsa bir önceki akşamın birincisi de yazılır. Kapatma: /otomasyon kapat ig_yaris_duyuru
def yaris_duyuru_gorseli(gun, dun, yol):
    """dun: (ad, il, sure_sn) ya da None."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1920
    f = lambda s, b=True: ImageFont.truetype(str(VARLIK / ('Poppins-Bold.ttf' if b else 'Poppins-Medium.ttf')), s)
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=(int(18 + 10 * t), int(28 + 18 * t), int(68 + 40 * t)))
    def orta(y, s, size, fill, bold=True):
        w = d.textlength(s, font=f(size, bold)); d.text(((W - w) / 2, y), s, font=f(size, bold), fill=fill)
    GOLD, INK, KIRMIZI, MUTED, TURUNCU = (242, 182, 50), (22, 38, 74), (214, 54, 48), (174, 189, 219), (255, 120, 70)
    ay = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
    g = datetime.strptime(gun, '%Y-%m-%d')
    rozet = f'BU AKŞAM 21:00 · {g.day} {ay[g.month - 1].upper()}'
    w = d.textlength(rozet, font=f(42)) + 80
    d.rounded_rectangle([(W - w) / 2, 170, (W + w) / 2, 250], 40, fill=KIRMIZI)
    orta(184, rozet, 42, (255, 255, 255))
    orta(300, 'Akşam', 120, (255, 255, 255))
    orta(430, 'Yarışı', 150, (255, 215, 106))
    orta(630, 'Türkiye aynı bulmacada · 15 dakika', 44, MUTED, False)
    orta(690, 'En hızlı bitiren kazanır!', 52, (255, 255, 255))
    y = 800
    d.rounded_rectangle([90, y, W - 90, y + 470], 50, fill=(40, 62, 120))
    renk = [(242, 182, 50), (200, 208, 222), (205, 127, 50)]
    for i, (no, odul) in enumerate([('1', '100 altın'), ('2', '60 altın'), ('3', '40 altın')]):
        yy = y + 40 + i * 100
        d.ellipse([150, yy, 230, yy + 80], fill=renk[i])
        d.text((190, yy + 40), no, font=f(50), fill=INK, anchor='mm')
        d.text((270, yy + 40), odul, font=f(56), fill=(255, 255, 255), anchor='lm')
    d.rounded_rectangle([130, y + 345, W - 130, y + 440], 47, fill=TURUNCU)
    orta(y + 362, 'Bitiren HERKESE +15 altın', 50, (255, 255, 255))
    orta(1310, 'İlk 100, memleketine puan kazandırır 🏙'.replace(' 🏙', ''), 44, MUTED, False)
    if dun:
        ad, il, su = dun
        dk, sn = int(su // 60), int(round(su % 60))
        d.rounded_rectangle([90, 1400, W - 90, 1560], 44, fill=(30, 48, 96))
        orta(1420, 'Dünün birincisi', 40, MUTED, False)
        orta(1475, f'{ad}{" · " + il if il else ""} · {dk}:{sn:02d}', 54, (255, 215, 106))
        orta(1590, 'Bu akşam sıra sende!', 56, (255, 255, 255))
    else:
        orta(1470, 'Bu akşam birinci sen ol!', 64, (255, 255, 255))
    orta(1680, 'Ana sayfadaki kırmızı karttan katıl', 40, MUTED, False)
    try:
        logo = Image.open(VARLIK / 'logo.png').convert('RGBA').resize((90, 90))
        im.paste(logo, (W // 2 - 170, 1760), logo)
    except OSError:
        pass
    d.text((W // 2 - 60, 1778), '@harfingo', font=f(44), fill=(255, 255, 255))
    MEDYA.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(MEDYA, 0o755)
    except OSError:
        pass
    im.save(yol, quality=92)
    try:
        os.chmod(yol, 0o644)
    except OSError:
        pass
    return yol


def _yaris_dun_birinci(gun):
    import sqlite3
    yol = Path('/var/lib/harfingo/yaris.db')
    if not yol.exists():
        return None
    dun = (datetime.strptime(gun, '%Y-%m-%d') - timedelta(days=1)).strftime('%Y-%m-%d')
    c = sqlite3.connect(f'file:{yol}?mode=ro', uri=True, timeout=5)
    try:
        r = c.execute('SELECT ad, il, sure FROM katilim WHERE gun = ? AND sure IS NOT NULL ORDER BY sure LIMIT 1', (dun,)).fetchone()
    finally:
        c.close()
    if not r:
        return None
    try:
        import sys
        sys.path.insert(0, str(REPO / 'sunucu' / 'api'))
        from isim_filtre import temiz_ad
    except Exception:
        temiz_ad = lambda x: x
    iller = json.loads((REPO / 'sunucu' / 'tools' / 'iller.json').read_text(encoding='utf-8'))
    return (_ad_kisa(temiz_ad(r[0] or '')), iller.get(str(r[1]), ''), r[2])


def yaris_duyuru_turu(tg_foto, tg):
    """Her gün 19:00-19:40 arası bir kez: onaylıysa duyuru story'si paylaşılır."""
    simdi = datetime.now(TR)
    if not (simdi.hour == 19 and simdi.minute < 40) or not acik('ig_yaris_duyuru'):
        return
    try:
        ayar = json.loads((REPO / 'instagram' / 'yaris-duyuru.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return
    gun = simdi.date().isoformat()
    if ayar.get('onay') is not True or gun < str(ayar.get('baslangic', '9999')):
        return
    d = _durum(); y = d.get('yaris_duyuru', {})
    if y.get('gun') == gun:
        return
    d['yaris_duyuru'] = {'gun': gun}; _kaydet(d)   # hata olsa da ikinci kez denemesin (çift paylaşım riski)
    ad = f'yaris-duyuru-{gun}-{random.randrange(10**6):06d}.jpg'
    yaris_duyuru_gorseli(gun, _yaris_dun_birinci(gun), MEDYA / ad)
    if not instagram.hazir():
        return tg('⚠️ Akşam Yarışı duyuru story\'si: Instagram hazır değil, paylaşılmadı.')
    try:
        instagram.story_paylas(f'https://{ALAN}/ig/{ad}')
        tg('📣 Akşam Yarışı duyuru story\'si paylaşıldı (19:00).')
    except Exception as e:
        tg(f'⚠️ Akşam Yarışı duyuru story\'si paylaşılamadı: {str(e)[:200]}')
