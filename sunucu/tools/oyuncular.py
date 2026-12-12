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
    simdi = time.time(); out = []
    for h in hesaplar:
        uid = h.get('localId', '')
        p = oyuncu.get(uid, {})
        giris = int(h.get('lastLoginAt', 0) or 0) / 1000
        yenile = _ts(h.get('lastRefreshAt'))
        oyun = _ts(p.get('updatedAt'))
        son = max(giris, yenile, oyun)
        ad = p.get('name') or adlar.get(uid) or ''
        seviye = int(p.get('levels', 0) or 0) if p else None   # None: sıralamaya henüz puan yazmamış
        out.append({
            'ad': ad, 'il': int(p.get('plate', 0) or 0), 'seviye': seviye, 'kelime': int(p.get('words', 0) or 0),
            'puan': int(p.get('points', 0) or 0), 'katilim': int(h.get('createdAt', 0) or 0) / 1000, 'son': son,
            'oynuyor': oyun > simdi - 300,          # son 5 dk'da puan eşitledi → şu an oynuyor
            'bos': not ad and not seviye and son - int(h.get('createdAt', 0) or 0) / 1000 < 600,  # açıp hemen bırakmış / çift hesap
            'kimlik': uid[:6], '_uid': uid,
        })
    out.sort(key=lambda x: (-x['oynuyor'], -x['son']))
    return out


def ozet(lst):
    t = time.time()
    return {'hesap': len(lst), 'adli': sum(1 for x in lst if x['ad']), 'bos': sum(1 for x in lst if x['bos']),
            'oynuyor': sum(1 for x in lst if x['oynuyor']), 'bugun': sum(1 for x in lst if x['son'] > t - 86400),
            'hafta': sum(1 for x in lst if x['son'] > t - 7 * 86400)}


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
        s.append(f'{nokta} {ad} · {str(x["seviye"]) + ". seviye" if x["seviye"] is not None else "seviye —"} · {x["puan"]} puan · {once(x["son"])} · katıldı {datetime.fromtimestamp(x["katilim"], TR):%d.%m %H:%M}')
    if len(lst) > n:
        s.append(f'… ve {len(lst) - n} hesap daha (tamamı panoda)')
    return '\n'.join(s)
