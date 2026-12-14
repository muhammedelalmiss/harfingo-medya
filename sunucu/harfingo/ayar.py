"""Ortak ayarlar: yollar, saat dilimi, gizli anahtarların okunması.

Gizli dosyalar (instagram.env, telegram.env) yalnızca root'a açıktır. Bu paket yetkisiz `harfingo` kullanıcısıyla
çalışır; systemd birimi bunları başlarken RuntimeDirectory'ye (/run/harfingo-ig) kopyalar. Elle çalıştırırken
(root) doğrudan /etc/harfingo okunur.
"""
import os
from datetime import timedelta, timezone
from pathlib import Path

TR = timezone(timedelta(hours=3))
REPO = Path(os.environ.get('HARFINGO_REPO', '/opt/harfingo/repo'))
CALISMA = Path(os.environ.get('RUNTIME_DIRECTORY', '/run/harfingo-ig'))
ETC = Path('/etc/harfingo')
DB_DSN = os.environ.get('HARFINGO_DB', 'dbname=harfingo')
ALAN = os.environ.get('HARFINGO_DOMAIN') or '49-12-226-254.sslip.io'

# Eski (dosya tabanlı) sistemin durum dosyaları — gölge karşılaştırma için yalnızca okunur.
ESKI_YAYIN_DURUM = Path('/var/lib/harfingo/ig_yayin.json')
ESKI_OTO_DURUM = Path('/var/lib/harfingo/ig_oto.json')


def env_dosyasi(ad):
    """'instagram' / 'telegram' → {ANAHTAR: değer}. Önce çalışma kopyası, sonra /etc/harfingo."""
    for yol in (CALISMA / f'{ad}.env', ETC / f'{ad}.env'):
        try:
            d = {}
            for s in yol.read_text(encoding='utf-8').splitlines():
                k, _, v = s.strip().partition('=')
                if k:
                    d[k] = v
            return d
        except OSError:
            continue
    return {}


def bot_onay_dosyasi():
    """Telegram botunun haftalık onay durumu (harfingo-bot yazar)."""
    for yol in (CALISMA / 'bot-instagram.json', Path('/var/lib/harfingo-bot/instagram.json')):
        if yol.exists():
            return yol
    return None
