"""Oyuncu listesi: Firebase hesapları + oyun içi ad ve ilerleme (pano, /oyuncular komutu ve yeni oyuncu bildirimi için).

Kaynaklar:
  * Firebase Auth (misafir hesaplar): katılım, son giriş/oturum yenileme
  * Firestore players/{uid}: ad, memleket plakası, biten seviye, kelime, puan, updatedAt (oynarken birkaç sn'de bir güncellenir)
  * Firestore names/{nameKey}: uid → ad (puanı olmayan ama ad seçmiş oyuncular için)
Not: Oyun misafir hesap kullanır; aynı kişi oyunu silip yeniden kurarsa ya da başka telefonda açarsa YENİ hesap oluşur.
Bu yüzden "hesap" sayısı gerçek kişi sayısından fazla olabilir; adı olmayan ve hiç ilerlemeyen hesaplar "boş" işaretlenir.
"""
import time
from datetime import datetime, timedelta, timezone

import firebase

TR = timezone(timedelta(hours=3))
IL_ADI = {i + 1: a for i, a in enumerate(['Adana', 'Adıyaman', 'Afyonkarahisar', 'Ağrı', 'Amasya', 'Ankara', 'Antalya', 'Artvin', 'Aydın', 'Balıkesir', 'Bilecik', 'Bingöl', 'Bitlis', 'Bolu', 'Burdur', 'Bursa', 'Çanakkale', 'Çankırı', 'Çorum', 'Denizli', 'Diyarbakır', 'Edirne', 'Elazığ', 'Erzincan', 'Erzurum', 'Eskişehir', 'Gaziantep', 'Giresun', 'Gümüşhane', 'Hakkari', 'Hatay', 'Isparta', 'Mersin', 'İstanbul', 'İzmir', 'Kars', 'Kastamonu', 'Kayseri', 'Kırklareli', 'Kırşehir', 'Kocaeli', 'Konya', 'Kütahya', 'Malatya', 'Manisa', 'Kahramanmaraş', 'Mardin', 'Muğla', 'Muş', 'Nevşehir', 'Niğde', 'Ordu', 'Rize', 'Sakarya', 'Samsun', 'Siirt', 'Sinop', 'Sivas', 'Tekirdağ', 'Tokat', 'Trabzon', 'Tunceli', 'Şanlıurfa', 'Uşak', 'Van', 'Yozgat', 'Zonguldak', 'Aksaray', 'Bayburt', 'Karaman', 'Kırıkkale', 'Batman', 'Şırnak', 'Bartın', 'Ardahan', 'Iğdır', 'Yalova', 'Karabük', 'Kilis', 'Osmaniye', 'Düzce'])}


def _ts(v):
    if not v:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return datetime.fromisoformat(str(v).replace('Z', '+00:00')).timestamp()
    except ValueError:
        return 0.0


def liste():
    hesaplar = firebase.kullanicilar()
    try:
        oyuncu = {p['id']: p for p in firebase.hepsi('players')}
    except Exception:
        oyuncu = {}
    try:
        adlar = {n.get('uid'): n.get('name') for n in firebase.hepsi('names') if n.get('uid')}
    except Exception:
        adlar = {}
    try:  # oyunun kendi bildirdiği ilerleme (ad seçmemiş oyuncular dahil): /v1/oyuncu/nabiz
        import sqlite3
        c = sqlite3.connect('file:/var/lib/harfingo/oyuncu_durum.db?mode=ro', uri=True, timeout=5)
        nabiz = {r[0]: r for r in c.execute('SELECT uid, ad, il, seviye, kelime, puan, surum, son FROM durum')}
        c.close()
    except Exception:
        nabiz = {}
    simdi = time.time(); out = []
    for h in hesaplar:
        uid = h.get('localId', '')
        p = oyuncu.get(uid, {})
        nb = nabiz.get(uid)
        giris = int(h.get('lastLoginAt', 0) or 0) / 1000
        yenile = _ts(h.get('lastRefreshAt'))
        oyun = max(_ts(p.get('updatedAt')), nb[7] if nb else 0)
        son = max(giris, yenile, oyun)
        ad = p.get('name') or adlar.get(uid) or (nb[1] if nb else '') or ''
        if nb and nb[3] is not None:
            seviye, kelime, puan, il = nb[3], nb[4] or 0, max(nb[5] or 0, int(p.get('points', 0) or 0)), nb[2] or int(p.get('plate', 0) or 0)
        elif p:
            seviye, kelime, puan, il = int(p.get('levels', 0) or 0), int(p.get('words', 0) or 0), int(p.get('points', 0) or 0), int(p.get('plate', 0) or 0)
        else:
            seviye, kelime, puan, il = None, 0, 0, 0   # henüz ilerleme bildirmedi (eski sürüm ya da hiç oynamadı)
        out.append({
            'ad': ad, 'il': il, 'seviye': seviye, 'kelime': kelime, 'surum': (nb[6] if nb else '') or '',
            'puan': puan, 'katilim': int(h.get('createdAt', 0) or 0) / 1000, 'son': son,
            'oynuyor': oyun > simdi - 420,          # son ~7 dk'da puan eşitledi ya da ilerleme bildirdi → şu an oynuyor
            'bos': not ad and not seviye and son - int(h.get('createdAt', 0) or 0) / 1000 < 600,  # açıp hemen bırakmış / çift hesap
            'kimlik': uid[:6], '_uid': uid,
            'google': any(pi.get('providerId') == 'google.com' for pi in h.get('providerUserInfo') or []),
        })
    out.sort(key=lambda x: (-x['oynuyor'], -x['son']))
    return out


def ozet(lst):
    t = time.time()
    return {'hesap': len(lst), 'adli': sum(1 for x in lst if x['ad']), 'bos': sum(1 for x in lst if x['bos']),
            'oynuyor': sum(1 for x in lst if x['oynuyor']), 'bugun': sum(1 for x in lst if x['son'] > t - 86400),
            'hafta': sum(1 for x in lst if x['son'] > t - 7 * 86400), 'google': sum(1 for x in lst if x.get('google'))}


def once(ts):
    if not ts:
        return '—'
    d = time.time() - ts
    if d < 300: return 'şimdi'
    if d < 3600: return f'{int(d // 60)} dk önce'
    if d < 86400: return f'{int(d // 3600)} sa önce'
    return f'{int(d // 86400)} gün önce'


def metin(lst, n=25):
    o = ozet(lst)
    s = [f'👥 Oyuncular: {o["hesap"]} hesap · {o["adli"]} adlı oyuncu · {o["bos"]} boş/çift hesap',
         f'Şu an oynayan {o["oynuyor"]} · bugün {o["bugun"]} · bu hafta {o["hafta"]}', '']
    for x in lst[:n]:
        nokta = '🟢' if x['oynuyor'] else ('🟡' if x['son'] > time.time() - 86400 else '⚪')
        ad = (x['ad'] or ('(boş hesap)' if x['bos'] else '(ad seçmedi)')) + (f' ({IL_ADI[x["il"]]})' if x['il'] in IL_ADI else '')
        s.append(f'{nokta} {ad} · {str(x["seviye"]) + ". seviye" if x["seviye"] is not None else "seviye —"} · {x["puan"]} puan{" · v" + x["surum"].split("+")[0] if x.get("surum") else ""} · {once(x["son"])} · katıldı {datetime.fromtimestamp(x["katilim"], TR):%d.%m %H:%M}')
    if len(lst) > n:
        s.append(f'… ve {len(lst) - n} hesap daha (tamamı panoda)')
    return '\n'.join(s)


def karne(lst, gun):
    """Kapalı test akşam karnesi: bugün oynayanlar / 2+ gündür girmeyenler (boş/çift hesaplar hariç)."""
    t = time.time()
    gercek = [x for x in lst if not x['bos']]
    def ad(x):
        a = x['ad'] or f'adsız #{x["kimlik"]}'
        ek = []
        if x['seviye'] is not None: ek.append(f'{x["seviye"]}. sv')
        if x.get('surum'): ek.append('v' + x['surum'].split('+')[0])
        return a + (f' ({", ".join(ek)})' if ek else '')
    bugun = [x for x in gercek if x['son'] > t - 86400]
    dun = [x for x in gercek if t - 2 * 86400 < x['son'] <= t - 86400]
    uyuyan = sorted([x for x in gercek if x['son'] <= t - 2 * 86400], key=lambda x: x['son'])
    s = [f'📋 Test karnesi · gün {min(gun, 14)}/14', f'🟢 Bugün oynayan {len(bugun)}: ' + (', '.join(ad(x) for x in bugun) or '—')]
    if dun:
        s.append(f'🟡 Dün girdi, bugün girmedi {len(dun)}: ' + ', '.join(ad(x) for x in dun))
    if uyuyan:
        s.append(f'🔴 2+ gündür girmeyen {len(uyuyan)}: ' + ', '.join(f'{ad(x)} · {once(x["son"])}' for x in uyuyan[:12]))
        s.append('Tanıdıklarına kısa bir "günün bulmacasına bak 🧩" mesajı testi canlı tutar.')
    g = sum(1 for x in gercek if x.get('google'))
    s.append(f'☁️ Google ile kayıtlı: {g}/{len([x for x in gercek if x["ad"]])} adlı oyuncu')
    eski = sum(1 for x in gercek if x['son'] > t - 7 * 86400 and not x.get('surum'))
    if eski:
        s.append(f'ℹ️ {eski} oyuncu henüz ilerleme bildiren yeni sürümde değil; güncelledikçe seviyeleri görünecek.')
    return '\n'.join(s)
