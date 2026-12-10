"""Sunucunun Firebase'e salt okunur erişimi (Firestore + Authentication), Google'ın REST arayüzleriyle.
Anahtar: /etc/harfingo/gcp.json (yalnızca root). Servis hesabı yalnızca okuma yetkisine sahiptir."""
import json, time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PROJE = 'harfingo-8c06e'
ANAHTAR = Path('/etc/harfingo/gcp.json')
TR = timezone(timedelta(hours=3))
DOCS = f'https://firestore.googleapis.com/v1/projects/{PROJE}/databases/(default)/documents'
_oturum = None


def hazir() -> bool:
    return ANAHTAR.exists()


def oturum():
    global _oturum
    if _oturum is None:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        cred = service_account.Credentials.from_service_account_file(
            str(ANAHTAR), scopes=['https://www.googleapis.com/auth/cloud-platform'])
        _oturum = AuthorizedSession(cred)
    return _oturum


def _deger(v):
    for k in ('integerValue', 'doubleValue', 'stringValue', 'booleanValue', 'timestampValue'):
        if k in v:
            return int(v[k]) if k == 'integerValue' else v[k]
    if 'mapValue' in v:
        return {k: _deger(x) for k, x in v['mapValue'].get('fields', {}).items()}
    if 'arrayValue' in v:
        return [_deger(x) for x in v['arrayValue'].get('values', [])]
    return None


def _belge(d):
    return {'id': d['name'].rsplit('/', 1)[1], **{k: _deger(v) for k, v in d.get('fields', {}).items()}}


def say(yol: str, koleksiyon: str) -> int:
    ust = f'{DOCS}/{yol}' if yol else DOCS
    r = oturum().post(f'{ust}:runAggregationQuery', json={'structuredAggregationQuery': {
        'structuredQuery': {'from': [{'collectionId': koleksiyon}]},
        'aggregations': [{'alias': 'n', 'count': {}}]}}, timeout=30)
    r.raise_for_status()
    for satir in r.json():
        if 'result' in satir:
            return int(satir['result']['aggregateFields']['n']['integerValue'])
    return 0


def ilk(yol: str, koleksiyon: str, alan: str, n: int = 10):
    ust = f'{DOCS}/{yol}' if yol else DOCS
    r = oturum().post(f'{ust}:runQuery', json={'structuredQuery': {
        'from': [{'collectionId': koleksiyon}],
        'orderBy': [{'field': {'fieldPath': alan}, 'direction': 'DESCENDING'}], 'limit': n}}, timeout=30)
    r.raise_for_status()
    return [_belge(s['document']) for s in r.json() if 'document' in s]


def hepsi(yol: str):
    """Bir koleksiyondaki tüm belgeler (sayfa sayfa)."""
    out, tok = [], None
    while True:
        r = oturum().get(f'{DOCS}/{yol}', params={'pageSize': 300, **({'pageToken': tok} if tok else {})}, timeout=60)
        r.raise_for_status()
        j = r.json()
        out += [_belge(d) for d in j.get('documents', [])]
        tok = j.get('nextPageToken')
        if not tok:
            return out


def kullanicilar():
    """Firebase Authentication kullanıcıları (anonim dahil): oluşturulma ve son etkinlik zamanları."""
    out, ofs = [], 0
    url = f'https://identitytoolkit.googleapis.com/v1/projects/{PROJE}/accounts:query'
    while True:
        r = oturum().post(url, json={'returnUserInfo': True, 'limit': '500', 'offset': str(ofs)}, timeout=60)
        r.raise_for_status()
        u = r.json().get('userInfo', [])
        out += u
        if len(u) < 500:
            return out
        ofs += 500


def hafta_anahtari(g: date) -> str:
    return (g - timedelta(days=g.weekday())).isoformat()


def ay_anahtari(g: date) -> str:
    return f'{g.year}-{g.month:02d}'


def ozet_satirlari(dun: date):
    """Günlük Telegram özetine eklenecek satırlar."""
    s = []
    bas = datetime(dun.year, dun.month, dun.day, tzinfo=TR).timestamp() * 1000
    son = bas + 86400000
    try:
        u = kullanicilar()
        yeni = sum(1 for x in u if bas <= int(x.get('createdAt', 0)) < son)
        def son_etkinlik(x):
            t = int(x.get('lastLoginAt', 0) or 0)
            if x.get('lastRefreshAt'):
                t = max(t, int(datetime.fromisoformat(x['lastRefreshAt'].replace('Z', '+00:00')).timestamp() * 1000))
            return t
        aktif = sum(1 for x in u if bas <= son_etkinlik(x) < son)
        s.append(f'👥 Oyuncu: {len(u)} toplam · dün {yeni} yeni, ~{aktif} aktif')
    except Exception as e:
        s.append(f'👥 Oyuncu sayısı alınamadı ({type(e).__name__})')
    try:
        bugun = dun + timedelta(days=1)
        s.append(f'🏅 Bu hafta ligde: {say("weeks/" + hafta_anahtari(bugun), "scores")} oyuncu · '
                 f'bu ay sezonda: {say("seasons/" + ay_anahtari(bugun), "players")} oyuncu')
        if bugun.weekday() == 0:  # pazartesi: geçen haftanın ligi bitti
            s.append('')
            s.append(f'🏆 Geçen haftanın ligi ({hafta_anahtari(dun)}) — ilk 10:')
            for i, p in enumerate(ilk('weeks/' + hafta_anahtari(dun), 'scores', 'score'), 1):
                s.append(f'   {i}. {p.get("name", "?")} — {p.get("score", 0)}')
        if bugun.day == 1:  # ayın ilk günü: geçen sezon bitti
            s.append('')
            s.append(f'🥇 {ay_anahtari(dun)} sezonu — ilk 10:')
            for i, p in enumerate(ilk('seasons/' + ay_anahtari(dun), 'players', 'points'), 1):
                s.append(f'   {i}. {p.get("name", "?")} — {p.get("points", 0)}')
    except Exception as e:
        s.append(f'🏅 Lig bilgisi alınamadı ({type(e).__name__})')
    return s


def yedekle(hedef_dir: Path, sakla: int = 30) -> str:
    bugun = datetime.now(TR).date()
    yollar = ['players']
    for g in (bugun, bugun - timedelta(days=7)):
        yollar.append(f'weeks/{hafta_anahtari(g)}/scores')
    for g in (bugun, bugun.replace(day=1) - timedelta(days=1)):
        yollar.append(f'seasons/{ay_anahtari(g)}/players')
    veri = {y: hepsi(y) for y in dict.fromkeys(yollar)}
    import gzip
    hedef_dir.mkdir(parents=True, exist_ok=True)
    f = hedef_dir / f'firestore-{bugun.isoformat()}.json.gz'
    with gzip.open(f, 'wt', encoding='utf-8') as out:
        json.dump({'zaman': datetime.now(TR).isoformat(), 'veri': veri}, out, ensure_ascii=False)
    f.chmod(0o600)
    for eski in sorted(hedef_dir.glob('firestore-*.json.gz'))[:-sakla]:
        eski.unlink()
    return f'{f.name}: ' + ', '.join(f'{y.split("/")[0]}={len(v)}' for y, v in veri.items())
