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
