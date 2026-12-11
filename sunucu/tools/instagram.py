"""Instagram (Instagram API with Instagram Login) — @harfingo hesabının kendi istatistikleri.

Belirteç: /etc/harfingo/instagram.env (IG_TOKEN=..., IG_YENILENDI=<unix zaman>), yalnızca root.
Kurulum: sudo harfingo-instagram-kur. Uzun ömürlü belirteç 60 gün geçerlidir; nabız her hafta yeniler.
Gerekli izinler: instagram_business_basic, instagram_business_manage_insights (ve yorum sayımı için
instagram_business_manage_comments).
"""
import json, os, time, unicodedata
from pathlib import Path
import requests

ENV = Path('/etc/harfingo/instagram.env')
IG_ID = '17841480316393348'  # @harfingo


def _taban():
    """Instagram Login belirteci (IG…) → graph.instagram.com/me; Birleşik Giriş sistem kullanıcısı belirteci (EAA…,
    süresiz) → graph.facebook.com/<IG hesap kimliği>."""
    t = ayar().get('IG_TOKEN', '')
    if t.startswith('IG'):
        return 'https://graph.instagram.com/v22.0', 'me'
    return 'https://graph.facebook.com/v22.0', ayar().get('IG_ID') or IG_ID


def ayar():
    d = {}
    try:
        for s in ENV.read_text(encoding='utf-8').splitlines():
            k, _, v = s.strip().partition('=')
            if k:
                d[k] = v
    except OSError:
        pass
    return d


def hazir():
    return bool(ayar().get('IG_TOKEN'))


def _get(yol, **p):
    api, ben = _taban()
    if yol == 'me' or yol.startswith('me/'):
        yol = ben + yol[2:]
    r = requests.get(f'{api}/{yol}', params={**p, 'access_token': ayar()['IG_TOKEN']}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f'Instagram {r.status_code}: {r.text[:200]}')
    return r.json()


def _post(yol, **p):
    api, ben = _taban()
    if yol == 'me' or yol.startswith('me/'):
        yol = ben + yol[2:]
    r = requests.post(f'{api}/{yol}', data={**p, 'access_token': ayar()['IG_TOKEN']}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f'Instagram {r.status_code}: {r.text[:300]}')
    return r.json()


def yorum_cevapla(yorum_id, mesaj):
    return _post(f'{yorum_id}/replies', message=mesaj).get('id')


def story_paylas(gorsel_url):
    """Herkese açık bir JPEG adresinden story paylaşır; medya kimliğini döndürür."""
    k = _post('me/media', image_url=gorsel_url, media_type='STORIES')['id']
    for _ in range(20):
        d = _get(k, fields='status_code')
        if d.get('status_code') == 'FINISHED':
            break
        if d.get('status_code') == 'ERROR':
            raise RuntimeError('Instagram medyayı işleyemedi')
        time.sleep(3)
    return _post('me/media_publish', creation_id=k).get('id')


def yenile(zorla=False):
    """Belirteci 7 günde bir yeniler (60 günlük süre sıfırlanır). Yeni belirteç dosyaya yazılır."""
    a = ayar()
    if not a.get('IG_TOKEN') or not a['IG_TOKEN'].startswith('IG'):
        return False  # sistem kullanıcısı belirteci süresizdir
    if not zorla and time.time() - float(a.get('IG_YENILENDI', 0) or 0) < 7 * 86400:
        return False
    r = requests.get('https://graph.instagram.com/refresh_access_token',
                     params={'grant_type': 'ig_refresh_token', 'access_token': a['IG_TOKEN']}, timeout=30)
    r.raise_for_status()
    yeni = r.json()['access_token']
    tmp = ENV.with_suffix('.tmp')
    old = os.umask(0o077)
    try:
        tmp.write_text(f'IG_TOKEN={yeni}\nIG_YENILENDI={int(time.time())}\n', encoding='utf-8')
    finally:
        os.umask(old)
    os.chmod(tmp, 0o600); tmp.replace(ENV)
    return True


def hesap():
    return _get('me', fields='username,followers_count,follows_count,media_count')


def gonderiler(n=20):
    m = _get('me/media', fields='id,caption,media_type,media_product_type,timestamp,like_count,comments_count,permalink', limit=n)
    out = []
    for g in m.get('data', []):
        metrikler = 'reach,saved,shares,total_interactions,views'
        try:
            ins = _get(f'{g["id"]}/insights', metric=metrikler)
            for x in ins.get('data', []):
                g[x['name']] = (x.get('values') or [{}])[0].get('value', x.get('total_value', {}).get('value'))
        except Exception:
            pass  # bazı türlerde (story süresi dolmuş vb.) içgörü olmayabilir
        g['caption'] = (g.get('caption') or '').split('\n')[0][:80]
        out.append(g)
    return out


def yorumlar(medya_id, n=100):
    return _get(f'{medya_id}/comments', fields='id,text,timestamp,username', limit=n).get('data', [])


def sade(s):
    """Büyük/küçük harf, boşluk ve Türkçe karakter duyarsız karşılaştırma için (kefalı = KEFALİ = kefali)."""
    s = s.replace('İ', 'i').replace('I', 'ı').lower()
    s = s.translate(str.maketrans('ıışğüöç', 'iisguoc'))
    s = ''.join(c for c in unicodedata.normalize('NFC', s) if c.isalnum())
    return s
