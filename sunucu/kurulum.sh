#!/usr/bin/env bash
# Harfingo sunucu kurulumu — Ubuntu 22.04 / 24.04, root olarak bir kez çalıştırılır.
# Kullanım:  curl -fsSL https://raw.githubusercontent.com/muhammedelalmiss/harfingo-medya/main/sunucu/kurulum.sh | sudo bash
set -euo pipefail
REPO_URL=https://github.com/muhammedelalmiss/harfingo-medya.git
DOMAIN_DEFAULT=49-12-226-254.sslip.io
say() { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }

[ "$(id -u)" = 0 ] || { echo "Root olarak çalıştır (sudo)."; exit 1; }
. /etc/os-release
case "$VERSION_ID" in 22.04|24.04) ;; *) echo "Bu betik Ubuntu 22.04/24.04 içindir (bulunan: $PRETTY_NAME)."; exit 1;; esac

DOMAIN="${HARFINGO_DOMAIN:-$DOMAIN_DEFAULT}"
say "Alan adı: $DOMAIN"
say "Yönetim paneli için şifre belirle (en az 10 karakter; ekranda görünmez)"
while :; do
  read -rsp "Şifre: " P1 </dev/tty; echo
  read -rsp "Tekrar: " P2 </dev/tty; echo
  [ "$P1" = "$P2" ] && [ ${#P1} -ge 10 ] && break
  echo "Şifreler aynı değil ya da çok kısa, tekrar dene."
done

say "Sistem güncelleniyor"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get -yq upgrade
apt-get -yq install git curl ufw fail2ban unattended-upgrades python3-venv debian-keyring debian-archive-keyring apt-transport-https gnupg

say "Otomatik güvenlik güncellemeleri"
dpkg-reconfigure -fnoninteractive unattended-upgrades

say "Takas alanı (2 GB)"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

say "Güvenlik duvarı (22, 80, 443)"
ufw allow OpenSSH >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null
ufw --force enable
systemctl enable --now fail2ban

say "Caddy (HTTPS sunucusu)"
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -q && apt-get -yq install caddy
fi

say "Harfingo kullanıcısı ve kodu"
id harfingo >/dev/null 2>&1 || useradd --system --home /opt/harfingo --shell /usr/sbin/nologin harfingo
mkdir -p /opt/harfingo
[ -d /opt/harfingo/repo/.git ] || git clone --quiet --depth 50 "$REPO_URL" /opt/harfingo/repo
python3 -m venv /opt/harfingo/venv
/opt/harfingo/venv/bin/pip install --quiet --upgrade pip
/opt/harfingo/venv/bin/pip install --quiet -r /opt/harfingo/repo/sunucu/api/requirements.txt
chown -R harfingo:harfingo /opt/harfingo
git config --global --add safe.directory /opt/harfingo/repo

say "Servisler"
cat > /etc/systemd/system/harfingo-api.service <<UNIT
[Unit]
Description=Harfingo icerik servisi
After=network.target
[Service]
User=harfingo
WorkingDirectory=/opt/harfingo/repo/sunucu/api
Environment=HARFINGO_ICERIK=/opt/harfingo/repo/sunucu/icerik
ExecStart=/opt/harfingo/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8080 --workers 2 --proxy-headers
Restart=always
NoNewPrivileges=true
ProtectSystem=full
PrivateTmp=true
[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/harfingo-update.service <<UNIT
[Unit]
Description=Harfingo GitHub guncellemesi
[Service]
Type=oneshot
ExecStart=/bin/bash /opt/harfingo/repo/sunucu/update.sh
UNIT
cat > /etc/systemd/system/harfingo-update.timer <<UNIT
[Unit]
Description=Harfingo guncellemesini 5 dakikada bir calistir
[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
UNIT

HASH=$(caddy hash-password --plaintext "$P1"); unset P1 P2
mkdir -p /etc/systemd/system/caddy.service.d
cat > /etc/systemd/system/caddy.service.d/harfingo.conf <<UNIT
[Service]
Environment=HARFINGO_DOMAIN=$DOMAIN
Environment=HARFINGO_ADMIN_USER=admin
Environment=HARFINGO_ADMIN_HASH=$HASH
UNIT
chmod 600 /etc/systemd/system/caddy.service.d/harfingo.conf
cp /opt/harfingo/repo/sunucu/Caddyfile /etc/caddy/Caddyfile

systemctl daemon-reload
systemctl enable --now harfingo-api harfingo-update.timer
systemctl restart caddy

say "Kontrol"
sleep 3
curl -fsS http://127.0.0.1:8080/health && echo
for i in $(seq 1 20); do
  if curl -fsS "https://$DOMAIN/v1/manifest" >/dev/null 2>&1; then break; fi; sleep 3
done
if curl -fsS "https://$DOMAIN/v1/manifest"; then
  echo; say "KURULUM TAMAM: https://$DOMAIN/v1/manifest  ·  Yönetim: https://$DOMAIN/admin/ (kullanıcı: admin)"
else
  echo; say "Servis çalışıyor ama HTTPS henüz hazır değil. Birkaç dakika sonra https://$DOMAIN/health adresini dene."
fi
