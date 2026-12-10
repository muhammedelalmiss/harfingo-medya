#!/usr/bin/env bash
# GitHub'daki değişiklikleri çeker; bir şey değiştiyse servisi yeniler. (systemd zamanlayıcısı 5 dk'da bir çalıştırır)
set -euo pipefail
REPO=/opt/harfingo/repo
export HOME=/root
git config --system --get-all safe.directory 2>/dev/null | grep -qx "$REPO" || git config --system --add safe.directory "$REPO"
cd "$REPO"
git fetch --quiet origin main
if [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] && [ "${1:-}" != "--force" ]; then exit 0; fi
OLD=$(git rev-parse HEAD)
git reset --quiet --hard origin/main
CHANGED=$(git diff --name-only "$OLD" HEAD -- sunucu/ || true)
echo "$(date -Is) güncellendi: $OLD -> $(git rev-parse --short HEAD)"
if echo "$CHANGED" | grep -q '^sunucu/api/requirements.txt' || [ "${1:-}" = "--force" ]; then
  /opt/harfingo/venv/bin/pip install --quiet -r sunucu/api/requirements.txt
fi
if echo "$CHANGED" | grep -q '^sunucu/api/' || [ "${1:-}" = "--force" ]; then
  systemctl restart harfingo-api
fi
if echo "$CHANGED" | grep -q '^sunucu/Caddyfile' || [ "${1:-}" = "--force" ]; then
  cp sunucu/Caddyfile /etc/caddy/Caddyfile && systemctl reload caddy
fi
# icerik/ değişiklikleri için yeniden başlatma gerekmez: servis dosyayı değişince kendisi yeniden okur.
