# Harfingo sunucusu

- `kurulum.sh` — Ubuntu sunucuya tek seferlik kurulum (Caddy + HTTPS, içerik servisi, güvenlik duvarı, otomatik güncelleme).
- `update.sh` — sunucu 5 dakikada bir bu depoyu çeker; değişiklik varsa uygular.
- `api/` — içerik servisi (FastAPI). Uç noktalar: `/health`, `/v1/manifest`, `/v1/levels.json`, `/admin/` (şifreli).
- `icerik/levels.json` — uygulamanın bölümleri ve kelimeleri. `tools/dart2json.py` ile `levels_data.dart`'tan üretilir.

Sırlar (şifre, anahtar) bu depoda **tutulmaz**; sunucuda `/etc/systemd/system/caddy.service.d/harfingo.conf` içindedir.
