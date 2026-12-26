#!/usr/bin/env bash
# Harfingo sunucu güncellemesi — systemd zamanlayıcısı 5 dakikada bir root olarak çalıştırır.
#  1) GitHub'daki değişiklikleri çeker.
#  2) Sunucu ayarlarını bu depodaki hale getirir (her adım yalnızca bir şey değiştiyse iş yapar).
#  3) Yeni içeriği doğrular; geçerliyse yayına alır, değilse yayındakini korur.
# Elle: sudo harfingo-update [--force]
set -euo pipefail
export HOME=/root PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
REPO=/opt/harfingo/repo
YAYIN=/opt/harfingo/yayin
VENV=/opt/harfingo/venv
FORCE=${1:-}
log() { echo "$(date -Is) $*"; }
# Aynı anda iki güncelleme çalışmasın (zamanlayıcı + günlük bulmaca üreticisi + elle çalıştırma).
exec 9>/run/harfingo-update.lock
flock -w 600 9 || { log "başka bir güncelleme sürüyor, atlandı"; exit 0; }

# Dosyayı istenen içerikle yazar; içerik zaten aynıysa dokunmaz. Değiştiyse 0, aynıysa 1 döner.
yaz() { # yaz HEDEF MOD  (içerik stdin'den)
  local tmp; tmp=$(mktemp)
  cat > "$tmp"
  if [ -f "$1" ] && cmp -s "$tmp" "$1"; then rm -f "$tmp"; return 1; fi
  install -o root -g root -m "$2" "$tmp" "$1"; rm -f "$tmp"; return 0
}

git config --system --get-all safe.directory 2>/dev/null | grep -qx "$REPO" || git config --system --add safe.directory "$REPO"
cd "$REPO"

# --- 1) GitHub ---------------------------------------------------------------
CHANGED=""
git fetch --quiet origin main
OLD=$(git rev-parse HEAD)
if [ "$OLD" != "$(git rev-parse origin/main)" ]; then
  git reset --quiet --hard origin/main
  CHANGED=$(git diff --name-only "$OLD" HEAD -- sunucu/ || true)
  log "güncellendi: ${OLD:0:7} -> $(git rev-parse --short HEAD)"
fi

# --- 2) Sunucu ayarları -----------------------------------------------------
# Kod ve Python ortamı yalnızca root'a ait olsun: içerik servisi (harfingo kullanıcısı)
# root'un çalıştırdığı hiçbir dosyayı değiştiremesin.
if [ "$(stat -c %U "$REPO")" != root ] || [ "$(stat -c %U "$VENV")" != root ] || [ "$(stat -c %U /opt/harfingo)" != root ]; then
  chown root:root /opt/harfingo
  chown -R root:root "$REPO" "$VENV"
  chmod -R go-w "$REPO" "$VENV"
  log "dosya sahipliği root yapıldı"
fi

# Bu betiğin kendisi root'a ait bir yerden çalışsın.
SELF_CHANGED=0
if ! cmp -s sunucu/update.sh /usr/local/sbin/harfingo-update; then
  install -o root -g root -m 755 sunucu/update.sh /usr/local/sbin/harfingo-update; SELF_CHANGED=1
fi

# Yardımcı komutlar (harfingo-telegram, harfingo-izle, harfingo-ozet, harfingo-telegram-kur)
install -d -m 700 /etc/harfingo
for f in sunucu/bin/*; do
  [ -f "$f" ] || continue
  cmp -s "$f" "/usr/local/sbin/$(basename "$f")" || install -o root -g root -m 755 "$f" "/usr/local/sbin/$(basename "$f")"
done

# Python paketleri
if ! cmp -s sunucu/api/requirements.txt "$VENV/.requirements" || [ "$FORCE" = --force ]; then
  "$VENV/bin/pip" install --quiet -r sunucu/api/requirements.txt
  cp sunucu/api/requirements.txt "$VENV/.requirements"
  CHANGED="$CHANGED"$'\nsunucu/api/requirements.txt'
fi

# --- 3) İçerik: taban + üretilen günlük bulmacalar → doğrula → yayına al -------
install -d -o root -g root -m 755 "$YAYIN"
install -d -o root -g root -m 755 /var/lib/harfingo-icerik
YENI="$YAYIN/.aday.json"
if ! /usr/bin/python3 -I sunucu/tools/gunluk.py birlestir sunucu/icerik/levels.json /var/lib/harfingo-icerik "$YENI" "$YAYIN/levels.json"; then
  log "UYARI: günlük bulmacalar eklenemedi, yalnızca taban içerik kullanılıyor"
  cp sunucu/icerik/levels.json "$YENI"
fi
if ! cmp -s "$YENI" "$YAYIN/levels.json"; then
  if SONUC=$(/usr/bin/python3 -I sunucu/tools/dogrula.py "$YENI" "$YAYIN/levels.json"); then
    chmod 644 "$YENI"
    mv -f "$YENI" "$YAYIN/levels.json"
    log "içerik yayında — $SONUC"
  else
    log "$SONUC"
    log "yeni içerik YAYINA ALINMADI; yayındaki içerik korunuyor"
    ICERIK_HATA=1
  fi
fi
rm -f "$YENI"

# Uygulama ayarları (duyuru, etkinlik, reklam sıklığı...): GitHub'daki ayarlar + Telegram'dan verilen
# ayarlar (/var/lib/harfingo-icerik/ayarlar_ek.json) birleştirilir, denetlenir ve yayına alınır.
AYAR="$YAYIN/.ayarlar.aday"
if /usr/bin/python3 -I -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
try:
    ek = json.load(open(sys.argv[2], encoding="utf-8"))
except (OSError, ValueError):
    ek = {}
import datetime
bugun = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date().isoformat()
for k, v in ek.items():
    # Süresi geçmiş otomatik duyuru (lig, sezon, bayram…) depodaki duyuruyu örtmesin; /duyurukaldir (bitişsiz) korunur.
    if k == "duyuru" and isinstance(v, dict) and v.get("metin") and v.get("bitis") and v["bitis"] < bugun:
        continue
    if isinstance(v, dict) and isinstance(d.get(k), dict): d[k].update(v)
    else: d[k] = v
open(sys.argv[3], "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1))
' sunucu/icerik/ayarlar.json /var/lib/harfingo-icerik/ayarlar_ek.json "$AYAR"; then
  if ! cmp -s "$AYAR" "$YAYIN/ayarlar.json"; then
    if SONUC=$(/usr/bin/python3 -I sunucu/tools/ayar_dogrula.py "$AYAR"); then
      chmod 644 "$AYAR" && mv -f "$AYAR" "$YAYIN/ayarlar.json"
      log "ayarlar yayında"
    else
      log "$SONUC"; log "yeni ayarlar YAYINA ALINMADI"; ICERIK_HATA=1
    fi
  fi
fi
rm -f "$AYAR"

# --- systemd birimleri -------------------------------------------------------
UNITS=0; API_UNIT=0
cp -p /etc/systemd/system/harfingo-api.service /etc/systemd/system/.harfingo-api.service.onceki 2>/dev/null || true
# Google anahtarı varsa içerik servisine (yalnızca okuma için, kopyası root dışında görünmeden) verilir.
CRED=""; [ -f /etc/harfingo/gcp.json ] && CRED="LoadCredential=gcp:/etc/harfingo/gcp.json"
if [ -f "$YAYIN/levels.json" ]; then
yaz /etc/systemd/system/harfingo-api.service 644 <<UNIT && UNITS=1 && API_UNIT=1 || true
[Unit]
Description=Harfingo icerik servisi
After=network.target
[Service]
User=harfingo
WorkingDirectory=/opt/harfingo/repo/sunucu/api
Environment=HARFINGO_ICERIK=/opt/harfingo/yayin
Environment=PYTHONDONTWRITEBYTECODE=1
EnvironmentFile=-/etc/harfingo/telegram.env
StateDirectory=harfingo
${CRED}
ExecStart=/opt/harfingo/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8080 --workers 2 --proxy-headers
Restart=always
NoNewPrivileges=true
ProtectSystem=full
ProtectHome=true
PrivateTmp=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictSUIDSGID=true
[Install]
WantedBy=multi-user.target
UNIT
fi
yaz /etc/systemd/system/harfingo-update.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo GitHub guncellemesi
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=15min
ExecStart=/usr/local/sbin/harfingo-update
UNIT
yaz /etc/systemd/system/harfingo-izle.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo sunucu kontrolu
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/harfingo-izle
UNIT
yaz /etc/systemd/system/harfingo-izle.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo sunucu kontrolu (5 dakikada bir)
[Timer]
OnBootSec=3min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-ozet.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo gunluk Telegram ozeti
[Service]
Type=oneshot
EnvironmentFile=-/etc/harfingo/telegram.env
ExecStart=/opt/harfingo/venv/bin/python -I /usr/local/sbin/harfingo-ozet
UNIT
yaz /etc/systemd/system/harfingo-ozet.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo gunluk ozet (09:00 TR = 06:00 UTC)
[Timer]
OnCalendar=*-*-* 06:00:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-gunluk.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo gunluk bulmaca uretici
[Service]
Type=oneshot
TimeoutStartSec=30min
Nice=10
EnvironmentFile=-/etc/harfingo/telegram.env
ExecStart=/usr/local/sbin/harfingo-gunluk
UNIT
yaz /etc/systemd/system/harfingo-gunluk.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo gunluk bulmaca uretici (03:20 TR)
[Timer]
OnCalendar=*-*-* 00:20:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-yedek.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo gece Firestore yedegi
[Service]
Type=oneshot
EnvironmentFile=-/etc/harfingo/telegram.env
ExecStart=/opt/harfingo/venv/bin/python -I /usr/local/sbin/harfingo-yedek
UNIT
yaz /etc/systemd/system/harfingo-yedek.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo gece yedegi (03:40 TR)
[Timer]
OnCalendar=*-*-* 00:40:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-oto@.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo oyuncu otomasyonu (%i)
[Service]
Type=oneshot
TimeoutStartSec=20min
EnvironmentFile=-/etc/harfingo/telegram.env
ExecStart=/usr/local/sbin/harfingo-oto %i
UNIT
yaz /etc/systemd/system/harfingo-oto-haftasonu.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo hafta sonu 2x altin (cuma 18:00 TR)
[Timer]
OnCalendar=Fri *-*-* 15:00:00 UTC
Persistent=true
Unit=harfingo-oto@haftasonu.service
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-oto-lig.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo haftalik lig duyurusu (pazartesi 09:30 TR)
[Timer]
OnCalendar=Mon *-*-* 06:30:00 UTC
Persistent=true
Unit=harfingo-oto@lig.service
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-oto-sezon.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo aylik sezon sampiyonu duyurusu (her ayin 1'i 09:45 TR)
[Timer]
OnCalendar=*-*-01 06:45:00 UTC
Persistent=true
Unit=harfingo-oto@sezon.service
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-rapor.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo haftalik is raporu
[Service]
Type=oneshot
TimeoutStartSec=15min
EnvironmentFile=-/etc/harfingo/telegram.env
ExecStart=/opt/harfingo/venv/bin/python /usr/local/sbin/harfingo-rapor
UNIT
yaz /etc/systemd/system/harfingo-rapor.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo haftalik is raporu (pazartesi 10:00 TR)
[Timer]
OnCalendar=Mon *-*-* 07:00:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-oto-ozelgun.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo ozel gun etkinlikleri (08:00 TR)
[Timer]
OnCalendar=*-*-* 05:00:00 UTC
Persistent=true
Unit=harfingo-oto@ozelgun.service
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-guvenlik.service 644 <<'UNIT' && { UNITS=1; GUVENLIK_UNIT=1; } || true
[Unit]
Description=Harfingo guvenlik nobetcisi (SSH girisi, saldiri ve HTTP seli alarmlari)
After=network-online.target fail2ban.service
[Service]
ExecStart=/opt/harfingo/venv/bin/python -u /usr/local/sbin/harfingo-guvenlik
Restart=always
RestartSec=20
Nice=10
[Install]
WantedBy=multi-user.target
UNIT
yaz /etc/systemd/system/harfingo-pushla.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo otomatik oyuncu bildirimleri (surum + gunluk)
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=10min
ExecStart=/opt/harfingo/venv/bin/python /usr/local/sbin/harfingo-pushla
UNIT
yaz /etc/systemd/system/harfingo-pushla.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo otomatik oyuncu bildirimleri (5 dakikada bir)
[Timer]
OnCalendar=*-*-* *:00/5:40
AccuracySec=20s
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-igyayin.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo Instagram paylasimcisi (onayli gunlerin paylasimlari)
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=20min
ExecStart=/opt/harfingo/venv/bin/python /usr/local/sbin/harfingo-igyayin
UNIT
yaz /etc/systemd/system/harfingo-igyayin.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo Instagram paylasimcisi (her dakika)
[Timer]
OnCalendar=*-*-* *:*:20
AccuracySec=5s
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-nabiz.service 644 <<'UNIT' && UNITS=1 && NABIZ_UNIT=1 || true
[Unit]
Description=Harfingo nabiz: canli pano verisi ve anlik Telegram bildirimleri
After=network-online.target
Wants=network-online.target
[Service]
ExecStart=/opt/harfingo/venv/bin/python -u /usr/local/sbin/harfingo-nabiz
Restart=always
RestartSec=20
Nice=5
NoNewPrivileges=true
[Install]
WantedBy=multi-user.target
UNIT
yaz /etc/systemd/system/harfingo-bot.service 644 <<'UNIT' && UNITS=1 && BOT_UNIT=1 || true
[Unit]
Description=Harfingo Telegram kontrol paneli
After=network-online.target
Wants=network-online.target
ConditionPathExists=/etc/harfingo/telegram.env
[Service]
ExecStart=/opt/harfingo/venv/bin/python -u /usr/local/sbin/harfingo-bot
Restart=always
RestartSec=10
NoNewPrivileges=true
[Install]
WantedBy=multi-user.target
UNIT
yaz /etc/systemd/system/harfingo-lansman.service 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo yayin gunu paketi (Play'de herkese acilinca otomatik)
After=network-online.target
ConditionPathExists=/etc/harfingo/telegram.env
[Service]
Type=oneshot
TimeoutStartSec=5min
ExecStart=/opt/harfingo/venv/bin/python -u /usr/local/sbin/harfingo-bot oto-yayin
UNIT
yaz /etc/systemd/system/harfingo-lansman.timer 644 <<'UNIT' && UNITS=1 || true
[Unit]
Description=Harfingo yayin gunu kontrolu (10 dakikada bir)
[Timer]
OnBootSec=4min
OnUnitActiveSec=10min
[Install]
WantedBy=timers.target
UNIT
if [ "$UNITS" = 1 ]; then systemctl daemon-reload; log "systemd birimleri güncellendi"; fi
if [ -f /etc/harfingo/telegram.env ]; then
  if ! systemctl is-enabled --quiet harfingo-bot 2>/dev/null; then
    systemctl enable --now harfingo-bot >/dev/null 2>&1 && log "Telegram kontrol paneli başlatıldı"
  elif [ "${BOT_UNIT:-0}" = 1 ] || ! cmp -s sunucu/bin/harfingo-bot "$VENV/.bot" ; then
    systemctl restart --no-block harfingo-bot && log "Telegram kontrol paneli yeniden başlatıldı"
  fi
  cp sunucu/bin/harfingo-bot "$VENV/.bot"
fi
if ! systemctl is-enabled --quiet harfingo-gunluk.timer 2>/dev/null; then
  systemctl enable harfingo-gunluk.timer >/dev/null 2>&1 && systemctl start harfingo-gunluk.timer
  systemctl start --no-block harfingo-gunluk.service   # ilk üretimi hemen yap
  log "günlük bulmaca üreticisi etkinleştirildi"
fi
if ! systemctl is-enabled --quiet harfingo-nabiz 2>/dev/null; then
  systemctl enable --now harfingo-nabiz >/dev/null 2>&1 && log "canlı pano toplayıcısı başlatıldı"
elif [ "${NABIZ_UNIT:-0}" = 1 ] || ! cat sunucu/bin/harfingo-nabiz sunucu/tools/*.py | cmp -s - "$VENV/.nabiz"; then
  systemctl restart --no-block harfingo-nabiz && log "canlı pano toplayıcısı yeniden başlatıldı"
fi
cat sunucu/bin/harfingo-nabiz sunucu/tools/*.py > "$VENV/.nabiz"
if ! systemctl is-enabled --quiet harfingo-guvenlik 2>/dev/null; then
  systemctl enable --now harfingo-guvenlik >/dev/null 2>&1 && log "güvenlik nöbetçisi başlatıldı"
elif [ "${GUVENLIK_UNIT:-0}" = 1 ] || ! cmp -s sunucu/bin/harfingo-guvenlik "$VENV/.guvenlik"; then
  systemctl restart --no-block harfingo-guvenlik && log "güvenlik nöbetçisi yeniden başlatıldı"
fi
cp sunucu/bin/harfingo-guvenlik "$VENV/.guvenlik"
for t in harfingo-izle.timer harfingo-ozet.timer harfingo-yedek.timer harfingo-oto-haftasonu.timer harfingo-oto-lig.timer harfingo-oto-ozelgun.timer harfingo-oto-sezon.timer harfingo-rapor.timer harfingo-igyayin.timer harfingo-pushla.timer harfingo-lansman.timer; do
  systemctl is-enabled --quiet "$t" 2>/dev/null || { systemctl enable --now "$t" >/dev/null 2>&1 && log "$t etkinleştirildi"; }
done

# --- Veritabanı (PostgreSQL) + Instagram bileşenleri (sunucu/harfingo, gölge mod) ----------------
# Her adım korumalıdır: bir şey olmazsa yalnızca uyarı yazılır; güncellemenin geri kalanı ve eski
# Instagram sistemi (harfingo-igyayin, nabızdaki ig_oto) hiç etkilenmez. Gölge modda hiçbir şey paylaşılmaz.
pgsu() { (cd / && runuser -u postgres -- "$@"); }
DB_HAZIR=0
if ! command -v pg_lsclusters >/dev/null 2>&1; then
  log "PostgreSQL kuruluyor"
  if DEBIAN_FRONTEND=noninteractive apt-get -yq install postgresql >/dev/null 2>&1; then
    log "PostgreSQL kuruldu"
  else
    log "UYARI: PostgreSQL kurulamadı (sonraki güncellemede tekrar denenecek)"
  fi
fi
if command -v pg_lsclusters >/dev/null 2>&1; then
  systemctl is-active --quiet postgresql || systemctl start postgresql || true
  if pgsu psql -tAc "SELECT 1" >/dev/null 2>&1; then
    DB_HAZIR=1
    if [ "$(pgsu psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='harfingo'" 2>/dev/null)" != 1 ]; then
      pgsu createuser harfingo && log "veritabanı rolü oluşturuldu" || DB_HAZIR=0
    fi
    if [ "$(pgsu psql -tAc "SELECT 1 FROM pg_database WHERE datname='harfingo'" 2>/dev/null)" != 1 ]; then
      pgsu createdb -O harfingo harfingo && log "veritabanı oluşturuldu" || DB_HAZIR=0
    fi
  else
    log "UYARI: PostgreSQL çalışmıyor"
  fi
fi
if [ "$DB_HAZIR" = 1 ] && ! cmp -s sunucu/harfingo/requirements.txt "$VENV/.harfingo-req"; then
  if "$VENV/bin/pip" install --quiet -r sunucu/harfingo/requirements.txt; then
    cp sunucu/harfingo/requirements.txt "$VENV/.harfingo-req"
  else
    log "UYARI: veritabanı paketleri kurulamadı"
  fi
fi
[ -f "$VENV/.harfingo-req" ] || DB_HAZIR=0
if [ "$DB_HAZIR" = 1 ]; then
  if ! GOC=$(cd / && runuser -u harfingo -- env PYTHONPATH="$REPO/sunucu" PYTHONDONTWRITEBYTECODE=1 "$VENV/bin/python" -m harfingo goc 2>&1); then
    log "UYARI: veritabanı göçü başarısız: $(echo "$GOC" | tail -1)"; DB_HAZIR=0
  elif [ -n "$GOC" ]; then
    log "$GOC"
  fi
fi
DB_UNITS=0
yaz /etc/systemd/system/harfingo-ig.service 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo Instagram bilesenleri (golge mod: ice aktar, topla, degerlendir, yayin karari)
After=network-online.target postgresql.service
[Service]
Type=oneshot
TimeoutStartSec=15min
User=harfingo
RuntimeDirectory=harfingo-ig
RuntimeDirectoryMode=0700
Environment=PYTHONPATH=/opt/harfingo/repo/sunucu
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=HARFINGO_IG_MOD=golge
ExecStartPre=+/bin/sh -c 'for f in instagram telegram; do [ -f /etc/harfingo/$$f.env ] && install -o harfingo -m 600 /etc/harfingo/$$f.env /run/harfingo-ig/$$f.env; done; [ -f /var/lib/harfingo-bot/instagram.json ] && install -o harfingo -m 600 /var/lib/harfingo-bot/instagram.json /run/harfingo-ig/bot-instagram.json; true'
ExecStart=/opt/harfingo/venv/bin/python -m harfingo tur --sessiz
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
UNIT
yaz /etc/systemd/system/harfingo-ig.timer 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo Instagram bilesenleri (10 dakikada bir)
[Timer]
OnCalendar=*-*-* *:03/10:00
AccuracySec=30s
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-ig-rapor.service 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo Instagram golge karsilastirma raporu
After=network-online.target postgresql.service
[Service]
Type=oneshot
User=harfingo
RuntimeDirectory=harfingo-ig-rapor
RuntimeDirectoryMode=0700
Environment=PYTHONPATH=/opt/harfingo/repo/sunucu
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=RUNTIME_DIRECTORY=/run/harfingo-ig-rapor
ExecStartPre=+/bin/sh -c '[ -f /etc/harfingo/telegram.env ] && install -o harfingo -m 600 /etc/harfingo/telegram.env /run/harfingo-ig-rapor/telegram.env; true'
ExecStart=/opt/harfingo/venv/bin/python -m harfingo rapor
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
UNIT
yaz /etc/systemd/system/harfingo-ig-rapor.timer 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo Instagram golge raporu (23:30 TR)
[Timer]
OnCalendar=*-*-* 20:30:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-db-yedek.service 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo veritabani yedegi (pg_dump, 14 gun)
After=postgresql.service
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'install -d -m 700 /var/backups/harfingo/db && cd / && runuser -u postgres -- pg_dump -Fc harfingo > /var/backups/harfingo/db/harfingo-$$(date +%%F).dump && find /var/backups/harfingo/db -name "*.dump" -mtime +14 -delete'
UNIT
yaz /etc/systemd/system/harfingo-db-yedek.timer 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo veritabani yedegi (03:50 TR)
[Timer]
OnCalendar=*-*-* 00:50:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-oyuncu-rapor.service 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo haftalik oyuncu tutma raporu (geri donus, kayip riski, takilma noktalari)
After=network-online.target postgresql.service
[Service]
Type=oneshot
User=harfingo
RuntimeDirectory=harfingo-oyuncu-rapor
RuntimeDirectoryMode=0700
Environment=PYTHONPATH=/opt/harfingo/repo/sunucu
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStartPre=+/bin/sh -c '[ -f /etc/harfingo/telegram.env ] && install -o harfingo -m 600 /etc/harfingo/telegram.env /run/harfingo-oyuncu-rapor/telegram.env; true'
ExecStart=/opt/harfingo/venv/bin/python -m harfingo oyuncu-rapor
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
UNIT
yaz /etc/systemd/system/harfingo-oyuncu-rapor.timer 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo haftalik oyuncu raporu (pazartesi 10:05 TR)
[Timer]
OnCalendar=Mon *-*-* 07:05:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
yaz /etc/systemd/system/harfingo-veri-gonder.service 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo sifreli ozet istatistikleri GitHub sunucu-veri dalina (haftalik icerik gorevi icin)
After=network-online.target postgresql.service
[Service]
Type=oneshot
TimeoutStartSec=10min
ExecStart=/usr/local/sbin/harfingo-veri-gonder
UNIT
yaz /etc/systemd/system/harfingo-veri-gonder.timer 644 <<'UNIT' && DB_UNITS=1 || true
[Unit]
Description=Harfingo ozet istatistik gonderimi (her gun 13:10 TR, pazar 20:30 TR)
[Timer]
OnCalendar=*-*-* 10:10:00 UTC
OnCalendar=Sun *-*-* 17:30:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
[ "$DB_UNITS" = 1 ] && systemctl daemon-reload && log "veritabanı birimleri güncellendi"
# Sunucunun GitHub yazma anahtarı: üret ve açık kısmını hemen Telegram'a gönder (veritabanından bağımsız, bir kez)
if [ ! -f /var/lib/harfingo-veri/anahtar-bildirildi ] && [ -f /etc/harfingo/telegram.env ]; then
  if /usr/local/sbin/harfingo-veri-gonder --anahtar >/dev/null 2>&1 && [ -f /var/lib/harfingo-veri/anahtar-bildirildi ]; then
    log "GitHub yazma anahtarı Telegram'a gönderildi"
  else
    log "UYARI: GitHub yazma anahtarı üretilemedi ya da gönderilemedi (ssh-keygen/Telegram)"
  fi
fi
# Anahtar GitHub'a eklenene kadar her güncellemede ilk gönderimi dene (erişim yoksa sessizce atlar); başarınca durur.
if [ "$DB_HAZIR" = 1 ] && [ -f /var/lib/harfingo-veri/anahtar-bildirildi ] && [ ! -f /var/lib/harfingo-veri/ilk-gonderim ]; then
  systemctl start --no-block harfingo-veri-gonder.service 2>/dev/null || true
fi
if [ "$DB_HAZIR" = 1 ]; then
  for t in harfingo-ig.timer harfingo-ig-rapor.timer harfingo-db-yedek.timer harfingo-veri-gonder.timer harfingo-oyuncu-rapor.timer; do
    systemctl is-enabled --quiet "$t" 2>/dev/null || { systemctl enable --now "$t" >/dev/null 2>&1 && log "$t etkinleştirildi"; } || true
  done
fi

saglikli() { for i in 1 2 3 4 5 6 7 8 9 10; do curl -fsS -m 3 http://127.0.0.1:8080/v1/manifest >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
if [ "$API_UNIT" = 1 ] || echo "$CHANGED" | grep -q '^sunucu/api/' || [ "$FORCE" = --force ]; then
  systemctl restart harfingo-api
  if saglikli; then
    log "içerik servisi yeniden başlatıldı"
  elif [ "$API_UNIT" = 1 ] && [ -f /etc/systemd/system/.harfingo-api.service.onceki ]; then
    cp -p /etc/systemd/system/.harfingo-api.service.onceki /etc/systemd/system/harfingo-api.service
    systemctl daemon-reload; systemctl restart harfingo-api
    log "UYARI: yeni servis ayarıyla içerik servisi açılmadı, önceki ayara dönüldü"
    API_HATA=1
  else
    log "UYARI: içerik servisi yeniden başlatıldı ama cevap vermiyor"
    API_HATA=1
  fi
fi

# --- Caddy: erişim kaydı ve yapılandırma ------------------------------------
install -d -o caddy -g caddy -m 755 /var/log/caddy
[ -f /var/log/caddy/harfingo.log ] || install -o caddy -g caddy -m 640 /dev/null /var/log/caddy/harfingo.log
if ! cmp -s sunucu/Caddyfile /etc/caddy/Caddyfile || [ "$FORCE" = --force ]; then
  cp -p /etc/caddy/Caddyfile /etc/caddy/Caddyfile.onceki 2>/dev/null || true
  cp sunucu/Caddyfile /etc/caddy/Caddyfile
  if systemctl reload caddy; then
    log "Caddy yapılandırması güncellendi"
  else
    cp -p /etc/caddy/Caddyfile.onceki /etc/caddy/Caddyfile && systemctl reload caddy || true
    log "UYARI: yeni Caddyfile yüklenemedi, önceki yapılandırmaya dönüldü"
    CADDY_HATA=1
  fi
fi

# --- fail2ban: yönetim paneli, HTTP seli, SSH (sıkı) ve tekrar edenler ----------
# Her kural tek tek denenir; yüklenemeyen kural kaldırılır, diğerleri (ve Ubuntu'nun SSH koruması) etkilenmez.
F2B_IZ=$(cat sunucu/fail2ban/*.conf | sha256sum | cut -c1-16)
if [ "$(cat /var/lib/harfingo-f2b 2>/dev/null)" != "$F2B_IZ" ]; then
  for f in sunucu/fail2ban/*-filter.conf; do
    ad=$(basename "$f" -filter.conf); install -m 644 "$f" "/etc/fail2ban/filter.d/$ad.conf"
  done
  for f in sunucu/fail2ban/*-jail.conf; do
    ad=$(basename "$f" -jail.conf); hapis=$(sed -n 's/^\[\(.*\)\]$/\1/p' "$f" | head -1)
    install -m 644 "$f" "/etc/fail2ban/jail.d/$ad.conf"
    if fail2ban-client -t >/dev/null 2>&1 && systemctl reload fail2ban && sleep 2 && fail2ban-client status "$hapis" >/dev/null 2>&1; then
      log "fail2ban kuralı etkin: $hapis"
    else
      rm -f "/etc/fail2ban/jail.d/$ad.conf"
      systemctl reload fail2ban || systemctl restart fail2ban || true
      log "UYARI: fail2ban kuralı yüklenemedi, kaldırıldı: $hapis"
    fi
  done
  echo "$F2B_IZ" > /var/lib/harfingo-f2b
fi

# --- Otomatik güvenlik güncellemeleri: gerekirse gece yeniden başlat ----------
# Sunucu saati UTC: 01:00 UTC = 04:00 Türkiye.
yaz /etc/apt/apt.conf.d/52harfingo-yeniden-baslatma 644 <<'APT' && log "otomatik yeniden başlatma ayarlandı (04:00 TR)" || true
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-WithUsers "true";
Unattended-Upgrade::Automatic-Reboot-Time "01:00";
APT

# --- Sertleştirme (16.12.2026, kullanıcı onayıyla) ------------------------------------------
# SSH: deneme hakkı/süre kısıtı ve kullanılmayan yönlendirmeler kapalı. Ubuntu'da sshd_config.d içinde ilk değer
# geçerlidir; 10- öneki cloud-init'in 50- dosyasından önce gelir. Geçersizse dosya geri alınır; mevcut oturumlar etkilenmez.
SSH_DEGISTI=0
yaz /etc/ssh/sshd_config.d/10-harfingo.conf 644 <<'SSHD' && SSH_DEGISTI=1 || true
# harfingo-update yönetir (sunucu/update.sh)
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
AllowAgentForwarding no
AllowTcpForwarding no
PermitEmptyPasswords no
ClientAliveInterval 300
ClientAliveCountMax 2
SSHD
# Yetkili SSH anahtarları: sunucu/ssh/yetkili_anahtarlar.pub içindeki AÇIK anahtarlar root'a eklenir (var olanlar silinmez).
if [ -f sunucu/ssh/yetkili_anahtarlar.pub ]; then
  install -d -m 700 /root/.ssh; touch /root/.ssh/authorized_keys; chmod 600 /root/.ssh/authorized_keys
  while IFS= read -r k; do
    case "$k" in ssh-ed25519\ *|ssh-rsa\ *|ecdsa-sha2-*\ *|sk-ssh-ed25519@openssh.com\ *) ;; *) continue ;; esac
    grep -qxF "$k" /root/.ssh/authorized_keys || { echo "$k" >> /root/.ssh/authorized_keys; log "SSH anahtarı eklendi: ${k:0:20}…"; }
  done < sunucu/ssh/yetkili_anahtarlar.pub
fi
# Parolalı giriş yalnızca kullanıcı anahtarla girişi doğruladıktan sonra kapatılır (sunucu/ssh/parola-kapat dosyası)
# ve root'ta en az bir anahtar varsa. Yoksa dosya kaldırılır: kimse dışarıda kalmasın.
if [ -f sunucu/ssh/parola-kapat ] && [ -s /root/.ssh/authorized_keys ] && grep -qE '^(ssh-|ecdsa-|sk-)' /root/.ssh/authorized_keys; then
  yaz /etc/ssh/sshd_config.d/05-harfingo-anahtar.conf 644 <<'SSHD' && SSH_DEGISTI=1 || true
# harfingo-update yönetir: yalnızca SSH anahtarıyla giriş
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
SSHD
elif [ -f /etc/ssh/sshd_config.d/05-harfingo-anahtar.conf ]; then
  rm -f /etc/ssh/sshd_config.d/05-harfingo-anahtar.conf; SSH_DEGISTI=1
fi
if [ "$SSH_DEGISTI" = 1 ]; then
  if sshd -t 2>/dev/null; then
    systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true
    log "SSH ayarları güncellendi"
  else
    rm -f /etc/ssh/sshd_config.d/10-harfingo.conf /etc/ssh/sshd_config.d/05-harfingo-anahtar.conf
    systemctl reload ssh 2>/dev/null || true
    log "UYARI: SSH ayarı doğrulanamadı, geri alındı"
  fi
fi
# Ağ: ICMP yönlendirme gönderme kapalı (sunucu yönlendirici değil), sahte kaynaklı paketler kaydedilir.
yaz /etc/sysctl.d/60-harfingo.conf 644 <<'SYSCTL' && { sysctl -q --system >/dev/null 2>&1 || true; log "ağ sertleştirmesi uygulandı"; } || true
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0
net.ipv4.conf.all.log_martians = 1
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.default.accept_redirects = 0
SYSCTL
# Oyun verileri yalnızca sahibine (harfingo) ve root'a açık
# (root'un yazdığı durum dosyalarını API (harfingo grubu) okuyabilsin: grup harfingo + okuma)
if [ -d /var/lib/harfingo ]; then
  if [ -n "$(find /var/lib/harfingo -maxdepth 1 -perm -o+r 2>/dev/null | head -1)" ]; then
    chmod -R o-rwx /var/lib/harfingo && log "oyun verisi izinleri kısıtlandı"
  fi
  if [ -n "$(find /var/lib/harfingo -maxdepth 1 -user root ! -group harfingo 2>/dev/null | head -1)" ] || \
     [ -n "$(find /var/lib/harfingo -maxdepth 1 -user root ! -perm -g+r 2>/dev/null | head -1)" ]; then
    find /var/lib/harfingo -maxdepth 1 -user root -exec chgrp harfingo {} + -exec chmod g+r {} + 2>/dev/null || true
  fi
fi

# --- Görsel üretimi sürerken üretilen görselleri kalıcı önbelleğe kopyala (iş süre sınırında kesilirse kaybolmasın) ---
mkdir -p /var/lib/harfingo-gorsel
for d in /tmp/tmp.*/*/; do
  [ -f "$d/../.gorsel" ] || ls "$d"*.png >/dev/null 2>&1 || continue
  id=$(basename "$d"); mkdir -p "/var/lib/harfingo-gorsel/$id"
  cp -n "$d"*.png "/var/lib/harfingo-gorsel/$id/" 2>/dev/null || true
done
# --- Hikâye Reels seslendirmesi: sunucu/ses/istek.json değişince arka planda (harfingo-seslendir) -------
SES_IZ=$(sha256sum sunucu/ses/istek.json 2>/dev/null | cut -c1-16 || true)
if [ -n "$SES_IZ" ] && [ "$SES_IZ" != "$(cat /var/lib/harfingo-ses-iz 2>/dev/null || true)" ] && [ -x /usr/local/sbin/harfingo-seslendir ]; then
  echo "$SES_IZ" > /var/lib/harfingo-ses-iz
  systemd-run --quiet --unit="harfingo-ses-$(date +%s)" --property=RuntimeMaxSec=14400 /usr/local/sbin/harfingo-seslendir \
    && log "seslendirme başlatıldı" || log "UYARI: seslendirme başlatılamadı"
fi

# --- GitHub derleme makinesi (self-hosted runner) kurulumu: arka planda, günde en çok bir deneme ----------
if [ -x /usr/local/sbin/harfingo-runner ] && [ ! -f /var/lib/harfingo-runner-kuruldu ] \
   && [ "$(date +%F)" != "$(cat /var/lib/harfingo-runner-deneme 2>/dev/null || true)" ] \
   && ! systemctl is-active --quiet harfingo-runner-kur 2>/dev/null; then
  date +%F > /var/lib/harfingo-runner-deneme
  systemd-run --unit=harfingo-runner-kur --collect -p RuntimeMaxSec=7200 /usr/local/sbin/harfingo-runner kur >/dev/null 2>&1 \
    && log "derleme makinesi kurulumu başlatıldı" || log "UYARI: derleme makinesi kurulumu başlatılamadı"
fi

[ -x /usr/local/sbin/harfingo-runner ] && [ -f /opt/ghrunner/.runner ] && [ ! -f /opt/ghrunner/.gradle/gradle.properties ] \
  && { timeout 300 /usr/local/sbin/harfingo-runner ayarla >/dev/null 2>&1 || true; }
[ -x /usr/local/sbin/harfingo-runner ] && [ -f /opt/ghrunner/.runner ] && ! systemctl is-active --quiet harfingo-runner 2>/dev/null \
  && { timeout 120 /usr/local/sbin/harfingo-runner onar >/dev/null 2>&1 || true; }

# derleme makinesi haftalık temizlik (pazartesi) ya da disk %80'i geçince
if [ -x /usr/local/sbin/harfingo-runner ] && [ -d /opt/ghrunner ]; then
  D=$(df --output=pcent / | tail -1 | tr -dc 0-9)
  if [ "${D:-0}" -ge 80 ] || { [ "$(date +%u)" = 1 ] && [ "$(date +%F)" != "$(cat /var/lib/harfingo-runner-temiz 2>/dev/null || true)" ]; }; then
    date +%F > /var/lib/harfingo-runner-temiz
    timeout 300 /usr/local/sbin/harfingo-runner temizle >/dev/null 2>&1 || true
  fi
fi

[ -x /usr/local/sbin/harfingo-runner ] && [ -d /opt/ghrunner ] && [ ! -f /var/lib/harfingo-runner-koru-v2 ] \
  && { timeout 120 /usr/local/sbin/harfingo-runner koru >/dev/null 2>&1 || true; }

# --- Uygulama içi ürünler listesi (salt okuma; günde bir kez) ----------
if [ -x /usr/local/sbin/harfingo-urunler ] && [ "$(date +%F)" != "$(cat /var/lib/harfingo-urunler-gun 2>/dev/null || true)" ]; then
  date +%F > /var/lib/harfingo-urunler-gun
  timeout 60 /usr/local/sbin/harfingo-urunler >/dev/null 2>&1 || true
fi

# --- Play Store ekran görüntüleri: play/ss/ekran*.png değişince Play'e yükle (harfingo-magaza gorsel) ----------
GORSEL_IZ=$(cat play/ss/ekran*.png play/feature1024x500.png 2>/dev/null | sha256sum | cut -c1-16 || true)
if [ -n "$GORSEL_IZ" ] && [ "$GORSEL_IZ" != "$(cat /var/lib/harfingo-gorsel-iz 2>/dev/null || true)" ] && [ -x /usr/local/sbin/harfingo-magaza ]; then
  echo "$GORSEL_IZ" > /var/lib/harfingo-gorsel-iz
  timeout 600 /usr/local/sbin/harfingo-magaza gorsel >/dev/null 2>&1 && log "mağaza görüntüleri yüklendi" || log "UYARI: mağaza görüntüleri yüklenemedi (ses.log)"
fi

# --- Play Store mağaza metni: play/magaza.json değişince Play'e uygula (harfingo-magaza) ----------
MAGAZA_IZ=$(sha256sum play/magaza.json 2>/dev/null | cut -c1-16 || true)
if [ -n "$MAGAZA_IZ" ] && [ "$MAGAZA_IZ" != "$(cat /var/lib/harfingo-magaza-iz 2>/dev/null || true)" ] && [ -x /usr/local/sbin/harfingo-magaza ]; then
  echo "$MAGAZA_IZ" > /var/lib/harfingo-magaza-iz
  timeout 120 /usr/local/sbin/harfingo-magaza >/dev/null 2>&1 && log "mağaza metni uygulandı" || log "UYARI: mağaza metni uygulanamadı (ses.log)"
fi

# --- Güvenlik denetimi (yalnızca okur): istek dosyası değişince ya da haftada bir --------------
DENETIM_IZ=$(cat sunucu/denetim/istek.txt 2>/dev/null || true)
if [ -f sunucu/bin/harfingo-denetim ] && { [ "$DENETIM_IZ" != "$(cat /var/lib/harfingo-denetim-iz 2>/dev/null || true)" ] || \
   [ -z "$(find /var/lib/harfingo/denetim.json -mtime -7 2>/dev/null)" ]; }; then
  echo "$DENETIM_IZ" > /var/lib/harfingo-denetim-iz
  timeout 300 /usr/local/sbin/harfingo-denetim >/dev/null 2>&1 && log "güvenlik denetimi yapıldı" || log "UYARI: güvenlik denetimi tamamlanamadı"
fi

[ "$SELF_CHANGED" = 1 ] && log "güncelleme betiği yenilendi"
if [ -n "${ICERIK_HATA:-}${CADDY_HATA:-}${API_HATA:-}" ]; then exit 1; fi
exit 0
