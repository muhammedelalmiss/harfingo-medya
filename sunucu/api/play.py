"""Google Play gerçek zamanlı geliştirici bildirimleri (RTDN) ve Telegram mesajları."""
import base64, json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

TR = timezone(timedelta(hours=3))
URUNLER = {  # Play Console'daki ürünler ve Türkiye fiyatları
    'gold_250': ('250 Altın', '39,99 ₺'),
    'gold_750': ('750 Altın', '99,99 ₺'),
    'gold_2000': ('2000 Altın', '219,99 ₺'),
    'gold_5000': ('5000 Altın', '449,99 ₺'),
    'starter': ('Başlangıç Paketi', '29,99 ₺'),
    'piggy': ('Kumbara', '49,99 ₺'),
    'no_ads': ('Reklamsız', '299,99 ₺'),
}
TEK_SEFERLIK = {'starter', 'no_ads'}
IADE_TURU = {1: 'tam iade', 2: 'kısmi iade'}


def urun(sku):
    ad, fiyat = URUNLER.get(sku, (sku or '?', ''))
    return f'{ad} ({fiyat})' if fiyat else ad


def coz(govde: dict):
    """Pub/Sub push gövdesini çözer. (mesaj_kimliği, bildirim) döner."""
    m = govde['message']
    veri = json.loads(base64.b64decode(m['data']).decode('utf-8'))
    return m.get('messageId') or m.get('message_id') or '', veri


def kayit_ve_metin(veri: dict):
    """Bildirimden (kayıt, telegram_metni) üretir. Tanımadığı bildirimde (None, None)."""
    zaman = datetime.fromtimestamp(int(veri.get('eventTimeMillis', time.time() * 1000)) / 1000, TR)
    saat = zaman.strftime('%d.%m %H:%M')
    if 'testNotification' in veri:
        return ({'tur': 'test', 'zaman': zaman.isoformat()},
                f'✅ Google Play test bildirimi ulaştı ({saat}). Satın alma bildirimleri çalışıyor.')
    o = veri.get('oneTimeProductNotification')
    if o:
        tip, sku = int(o.get('notificationType', 0)), o.get('sku', '')
        if tip == 1:
            return ({'tur': 'satis', 'sku': sku, 'zaman': zaman.isoformat()},
                    f'💰 Yeni satın alma: {urun(sku)}\n🕒 {saat}')
        if tip == 2:
            return ({'tur': 'bekleyen_iptal', 'sku': sku, 'zaman': zaman.isoformat()},
                    f'⏳ Bekleyen bir ödeme iptal edildi: {urun(sku)} ({saat})')
    v = veri.get('voidedPurchaseNotification')
    if v:
        tur = IADE_TURU.get(int(v.get('refundType', 0)), 'iptal')
        return ({'tur': 'iade', 'siparis': v.get('orderId', ''), 'zaman': zaman.isoformat()},
                f'↩️ Satın alma geri alındı ({tur}) — sipariş {v.get("orderId", "?")} ({saat})')
    return None, None


def kaydet(kayit: dict):
    d = Path(os.environ.get('STATE_DIRECTORY', '/var/lib/harfingo'))
    try:
        with open(d / 'satislar.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + '\n')
    except OSError:
        pass


def telegram(metin: str) -> bool:
    tok, chat = os.environ.get('TELEGRAM_TOKEN'), os.environ.get('TELEGRAM_CHAT')
    if not tok or not chat:  # elle çalıştırılan komutlar (root): ayarı dosyadan oku
        try:
            for satir in open('/etc/harfingo/telegram.env', encoding='utf-8'):
                k, _, v = satir.strip().partition('=')
                if k == 'TELEGRAM_TOKEN': tok = tok or v
                if k == 'TELEGRAM_CHAT': chat = chat or v
        except OSError:
            pass
    if not tok or not chat:
        print('telegram ayarı yok (TELEGRAM_TOKEN/TELEGRAM_CHAT)', flush=True)
        return False
    istek = urllib.request.Request(
        f'https://api.telegram.org/bot{tok}/sendMessage',
        data=urllib.parse.urlencode({'chat_id': chat, 'text': metin, 'disable_web_page_preview': 'true'}).encode())
    try:
        with urllib.request.urlopen(istek, timeout=10) as r:
            return r.status == 200
    except Exception as e:
        print(f'telegram gönderilemedi: {type(e).__name__}: {e}', flush=True)
        return False


# --- Google Play Developer API: satın alma doğrulama ---------------------------
PAKET = 'com.harfingo.harfingo'
_play = None


def _anahtar_yolu():
    d = os.environ.get('CREDENTIALS_DIRECTORY')
    for p in ([Path(d) / 'gcp'] if d else []) + [Path('/etc/harfingo/gcp.json')]:
        if p.exists():
            return p
    return None


def play_hazir() -> bool:
    return _anahtar_yolu() is not None


def _play_oturum():
    global _play
    if _play is None:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        cred = service_account.Credentials.from_service_account_file(
            str(_anahtar_yolu()), scopes=['https://www.googleapis.com/auth/androidpublisher'])
        _play = AuthorizedSession(cred)
    return _play


class Gecersiz(Exception):
    pass


def satin_alma(sku: str, token: str) -> dict:
    """Play'e satın almayı sorar. Token geçersizse Gecersiz, Play'e ulaşılamazsa başka bir hata fırlatır."""
    url = (f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PAKET}'
           f'/purchases/products/{urllib.parse.quote(sku, safe="")}/tokens/{urllib.parse.quote(token, safe="")}')
    r = _play_oturum().get(url, timeout=15)
    if r.status_code in (400, 404, 410):
        raise Gecersiz(f'HTTP {r.status_code}: {r.text[:150]}')
    r.raise_for_status()
    return r.json()


# --- Kullanılan satın alma belirteçleri (aynı satın alma iki hesaba verilmesin) ---
def _db():
    import sqlite3
    d = Path(os.environ.get('STATE_DIRECTORY', '/var/lib/harfingo'))
    c = sqlite3.connect(d / 'satin_almalar.db', timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS jeton (ozet TEXT PRIMARY KEY, sku TEXT, uid TEXT, siparis TEXT, test INT, zaman TEXT)')
    return c


def jeton_kaydet(sku, token, uid, siparis, test) -> bool:
    """Belirteci bu kullanıcıya bağlar. Başka bir kullanıcıya bağlıysa False döner."""
    import hashlib
    oz = hashlib.sha256(token.encode()).hexdigest()
    with _db() as c:
        row = c.execute('SELECT uid FROM jeton WHERE ozet=?', (oz,)).fetchone()
        if row:
            return row[0] == uid
        c.execute('INSERT INTO jeton VALUES (?,?,?,?,?,?)',
                  (oz, sku, uid, siparis, int(test), datetime.now(TR).isoformat(timespec='seconds')))
        return True


def jeton_var(token) -> bool:
    import hashlib
    with _db() as c:
        return c.execute('SELECT 1 FROM jeton WHERE ozet=?', (hashlib.sha256(token.encode()).hexdigest(),)).fetchone() is not None


def dogrula(sku: str, token: str, uid: str) -> dict:
    """Uygulamanın teslim etmeden önce sorduğu doğrulama. durum: gecerli | gecersiz | bekliyor."""
    if sku not in URUNLER:
        return {'durum': 'gecersiz', 'neden': 'urun'}
    try:
        p = satin_alma(sku, token)
    except Gecersiz as e:
        return {'durum': 'gecersiz', 'neden': 'play', 'ayrinti': str(e)}
    durum = int(p.get('purchaseState', 0))
    if durum == 2:
        return {'durum': 'bekliyor'}
    if durum != 0:
        return {'durum': 'gecersiz', 'neden': 'iptal'}
    test = p.get('purchaseType') == 0
    if sku in TEK_SEFERLIK:
        # Reklamsız / başlangıç paketi Google hesabına aittir; yeniden yüklemede (yeni oyuncu kimliğiyle)
        # geri yüklenebilmeli. Play'in "satın alındı" demesi yeterli.
        return {'durum': 'gecerli', 'test': test}
    hesap = p.get('obfuscatedExternalAccountId')
    if hesap and hesap != uid:
        return {'durum': 'gecersiz', 'neden': 'hesap', 'ayrinti': f'uid {"boş" if not uid else "farklı"}'}
    # Android'de uygulama (in_app_purchase, autoConsume) altın paketlerini doğrulamadan ÖNCE tüketir; bu yüzden
    # "tüketilmiş" tek başına ret nedeni değil. Daha önce hiç görülmemiş bir belirteç ancak yeni bir satın almaysa
    # (son 3 gün) kabul edilir; eski/çalıntı belirteçlerin sonradan bozdurulması engellenir.
    if int(p.get('consumptionState', 0)) == 1 and not jeton_var(token):
        yas = time.time() - int(p.get('purchaseTimeMillis', 0) or 0) / 1000
        if yas > 3 * 86400:
            return {'durum': 'gecersiz', 'neden': 'kullanilmis', 'ayrinti': f'{int(yas // 86400)} günlük satın alma'}
    if not jeton_kaydet(sku, token, uid, p.get('orderId', ''), test):
        return {'durum': 'gecersiz', 'neden': 'baska_hesap'}
    return {'durum': 'gecerli', 'test': test}


def zenginlestir(veri: dict, kayit: dict, metin: str):
    """RTDN satın almasını Play'e sorup test/gerçek ayrımı ve ülkeyi ekler; sonra kaydeder ve Telegram'a yazar."""
    o = veri.get('oneTimeProductNotification') or {}
    if kayit.get('tur') == 'satis' and play_hazir() and o.get('purchaseToken'):
        try:
            p = satin_alma(o.get('sku', ''), o['purchaseToken'])
            kayit['test'] = p.get('purchaseType') == 0
            kayit['ulke'] = p.get('regionCode', '')
            kayit['siparis'] = p.get('orderId', '')
            if kayit['test']:
                metin = metin.replace('💰 Yeni satın alma', '🧪 TEST satın alma (ücretsiz)')
            elif kayit['ulke']:
                metin += f' · 🌍 {kayit["ulke"]}'
        except Exception as e:
            print(f'rtdn: Play sorgusu başarısız: {type(e).__name__}: {e}', flush=True)
    kaydet(kayit)
    telegram(metin)
