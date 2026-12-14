"""Telegram bildirim adaptörü."""
import requests

from .. import ayar


def gonder(metin):
    env = ayar.env_dosyasi('telegram')
    if not env.get('TELEGRAM_TOKEN') or not env.get('TELEGRAM_CHAT'):
        print(metin, flush=True)
        return False
    try:
        requests.post(f'https://api.telegram.org/bot{env["TELEGRAM_TOKEN"]}/sendMessage',
                      data={'chat_id': env['TELEGRAM_CHAT'], 'text': metin[:4000], 'disable_web_page_preview': 'true'},
                      timeout=20)
        return True
    except Exception as e:
        print('telegram:', e, flush=True)
        return False
