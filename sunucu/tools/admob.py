"""AdMob kazanç raporu (AdMob API, salt okunur). Kimlik: /etc/harfingo/admob.json (yalnızca root),
kurulum: sudo harfingo-admob-kur. Tutarlar hesabın para biriminde (TRY) mikro birimden çevrilir."""
import json
from datetime import date, timedelta
from pathlib import Path
import requests

DOSYA = Path('/etc/harfingo/admob.json')


def hazir():
    return DOSYA.exists()


def _erisim():
    d = json.loads(DOSYA.read_text())
    r = requests.post('https://oauth2.googleapis.com/token', data={
        'client_id': d['client_id'], 'client_secret': d['client_secret'],
        'refresh_token': d['refresh_token'], 'grant_type': 'refresh_token'}, timeout=30)
    r.raise_for_status()
    return r.json()['access_token']


def hesap(t=None):
    t = t or _erisim()
    r = requests.get('https://admob.googleapis.com/v1/accounts', headers={'Authorization': f'Bearer {t}'}, timeout=30)
    r.raise_for_status()
    a = r.json()['account'][0]
    return a['name'], a.get('currencyCode', 'TRY')


def gunluk(bas, bit, t=None):
    """{gün: (kazanç, gösterim, tıklama)}"""
    t = t or _erisim()
    ad, _ = hesap(t)
    g = lambda d: {'year': d.year, 'month': d.month, 'day': d.day}
    r = requests.post(f'https://admob.googleapis.com/v1/{ad}/networkReport:generate', headers={'Authorization': f'Bearer {t}'},
                      json={'reportSpec': {'dateRange': {'startDate': g(bas), 'endDate': g(bit)}, 'dimensions': ['DATE'],
                                           'metrics': ['ESTIMATED_EARNINGS', 'IMPRESSIONS', 'CLICKS']}}, timeout=60)
    r.raise_for_status()
    out = {}
    for parca in r.json():
        row = parca.get('row')
        if not row:
            continue
        gun = row['dimensionValues']['DATE']['value']
        m = row['metricValues']
        out[f'{gun[:4]}-{gun[4:6]}-{gun[6:]}'] = (int(m.get('ESTIMATED_EARNINGS', {}).get('microsValue', 0)) / 1e6,
                                                   int(m.get('IMPRESSIONS', {}).get('integerValue', 0)),
                                                   int(m.get('CLICKS', {}).get('integerValue', 0)))
    return out


def ozet_satirlari(dun):
    t = _erisim(); _, para = hesap(t)
    bas = date(2026, 11, 1)
    v = gunluk(bas, dun, t)
    d = v.get(dun.isoformat(), (0, 0, 0))
    ay = sum(x[0] for k, x in v.items() if k[:7] == dun.isoformat()[:7])
    top = sum(x[0] for x in v.values())
    tl = lambda x: f'{x:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.') + (' ₺' if para == 'TRY' else ' ' + para)
    satir = [f'📺 Reklam: dün {tl(d[0])} ({d[1]} gösterim) · bu ay {tl(ay)} · toplam tahmini {tl(top)}']
    if para == 'TRY':
        kalan = max(0.0, 200 - top)
        satir.append('   💸 Ödeme eşiği (200 ₺) aşıldı; ayın 21\'inde ödeme beklenir.' if kalan == 0 else f'   Ödeme eşiğine (200 ₺) kalan: {tl(kalan)}')
    return satir


def anomali(bugun):
    """Geçersiz tıklama riski: [(gün, açıklama)]. Bugün ve dün için bakılır (AdMob verisi birkaç saat gecikmeli gelir).
    Kural: CTR ≥ %5 ve en az 5 tıklama, ya da tıklama sayısı son 7 günün ortalamasının 3 katını (+3) aşmış ve ≥ 10."""
    v = gunluk(bugun - timedelta(days=8), bugun)
    out = []
    for g in (bugun - timedelta(days=1), bugun):
        k = g.isoformat(); _, gos, tik = v.get(k, (0, 0, 0))
        once = [v.get((g - timedelta(days=i)).isoformat(), (0, 0, 0))[2] for i in range(1, 8)]
        ort = sum(once) / 7
        ctr = tik / gos if gos else 0
        if tik >= 5 and ctr >= 0.05:
            out.append((k, f'{tik} tıklama / {gos} gösterim (tıklama oranı %{ctr * 100:.1f}; normali %1-2)'))
        elif tik >= 10 and tik > 3 * ort + 3:
            out.append((k, f'{tik} tıklama (son 7 gün ortalaması {ort:.1f})'))
    return out
