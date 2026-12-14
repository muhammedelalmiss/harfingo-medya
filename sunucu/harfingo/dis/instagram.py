"""Instagram Graph API istemcisi (dış sistem adaptörü). Bileşenler Instagram'a yalnızca bu sınıf üzerinden gider.

Okuma (hesap, gönderiler, içgörüler, yorumlar) ve yayın (medya kabı + media_publish) ayrı yöntemlerdedir; gölge modda
yalnızca okuma yöntemleri çağrılır.
"""
import time

import requests

from .. import ayar

IG_ID = '17841480316393348'  # @harfingo
SURUM = 'v22.0'


class InstagramHatasi(RuntimeError):
    pass


class Instagram:
    def __init__(self, token=None, ig_id=None, oturum=None):
        env = ayar.env_dosyasi('instagram')
        self.token = token or env.get('IG_TOKEN', '')
        self.ig_id = ig_id or env.get('IG_ID') or IG_ID
        self.http = oturum or requests.Session()
        self.cagri = 0   # bu çalışmadaki API çağrısı sayısı (hız sınırı takibi)

    @property
    def hazir(self):
        return bool(self.token)

    def _taban(self):
        # Instagram Login belirteci (IG…) → graph.instagram.com/me; sistem kullanıcısı belirteci → graph.facebook.com/<id>
        if self.token.startswith('IG'):
            return f'https://graph.instagram.com/{SURUM}', 'me'
        return f'https://graph.facebook.com/{SURUM}', self.ig_id

    def _yol(self, yol):
        api, ben = self._taban()
        if yol == 'me' or yol.startswith('me/'):
            yol = ben + yol[2:]
        return f'{api}/{yol}'

    def get(self, yol, **p):
        self.cagri += 1
        r = self.http.get(self._yol(yol), params={**p, 'access_token': self.token}, timeout=30)
        if r.status_code != 200:
            raise InstagramHatasi(f'Instagram {r.status_code}: {r.text[:200]}')
        return r.json()

    def post(self, yol, **p):
        self.cagri += 1
        r = self.http.post(self._yol(yol), data={**p, 'access_token': self.token}, timeout=60)
        if r.status_code != 200:
            raise InstagramHatasi(f'Instagram {r.status_code}: {r.text[:300]}')
        return r.json()

    # ---------- okuma ----------
    def hesap(self):
        return self.get('me', fields='username,followers_count,follows_count,media_count')

    def gonderiler(self, n=25):
        return self.get('me/media', fields='id,caption,media_type,media_product_type,timestamp,like_count,comments_count,permalink',
                        limit=n).get('data', [])

    def icgoru(self, medya_id):
        out = {}
        ins = self.get(f'{medya_id}/insights', metric='reach,saved,shares,total_interactions,views')
        for x in ins.get('data', []):
            out[x['name']] = (x.get('values') or [{}])[0].get('value', x.get('total_value', {}).get('value'))
        return out

    def yorumlar(self, medya_id, n=100):
        """Tüm sayfalarıyla (en fazla 1000 yorum)."""
        out, sayfa = [], self.get(f'{medya_id}/comments', fields='id,text,timestamp,username', limit=n)
        while True:
            out += sayfa.get('data', [])
            sonraki = sayfa.get('paging', {}).get('next')
            if not sonraki or len(out) >= 1000:
                return out
            self.cagri += 1
            r = self.http.get(sonraki, timeout=30)
            if r.status_code != 200:
                return out
            sayfa = r.json()

    # ---------- yayın ----------
    def yayinla(self, alanlar, bekle=600):
        """Medya kabı oluşturur, işlenmesini bekler ve yayınlar. (medya kimliği, bağlantı) döndürür."""
        k = self.post('me/media', **alanlar)['id']
        bitis = time.time() + bekle
        while True:
            d = self.get(k, fields='status_code,status')
            if d.get('status_code') == 'FINISHED':
                break
            if d.get('status_code') in ('ERROR', 'EXPIRED'):
                raise InstagramHatasi(f'Instagram medyayı işleyemedi: {d.get("status")}')
            if time.time() > bitis:
                raise InstagramHatasi('Instagram medyayı zamanında işlemedi')
            time.sleep(5)
        try:
            mid = self.post('me/media_publish', creation_id=k)['id']
        except Exception as e:
            raise InstagramHatasi(f'media_publish: {e}')
        try:
            link = self.get(mid, fields='permalink').get('permalink', '')
        except Exception:
            link = ''
        return mid, link
