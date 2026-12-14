# Harfingo sunucusu

- `kurulum.sh` — Ubuntu sunucuya tek seferlik kurulum (Caddy + HTTPS, içerik servisi, güvenlik duvarı, otomatik güncelleme).
- `update.sh` — sunucu 5 dakikada bir bu depoyu çeker; değişiklik varsa uygular.
- `api/` — içerik servisi (FastAPI). Uç noktalar: `/health`, `/v1/manifest`, `/v1/levels.json`, `/admin/` (şifreli).
- `icerik/levels.json` — uygulamanın bölümleri ve kelimeleri. `tools/dart2json.py` ile `levels_data.dart`'tan üretilir.

Sırlar (şifre, anahtar) bu depoda **tutulmaz**; sunucuda `/etc/systemd/system/caddy.service.d/harfingo.conf` içindedir.

## Güvenlik ve işleyiş
- `update.sh` root olarak `/usr/local/sbin/harfingo-update` konumundan çalışır; depo ve Python ortamı root'a aittir. İçerik servisi ayrı ve yetkisiz `harfingo` kullanıcısıyla çalışır.
- Yeni `levels.json` önce `tools/dogrula.py` ile (uygulamadaki kurallarla) denetlenir; geçerliyse `/opt/harfingo/yayin/` klasörüne alınır. Geçersizse yayındaki içerik korunur ve hata `journalctl -u harfingo-update` kaydına düşer. İçerik değişip `version` aynı kalırsa da reddedilir.
- Caddy erişim kaydı: `/var/log/caddy/harfingo.log` (JSON). fail2ban, yönetim paneline 10 dakikada 8 yanlış şifre deneyen adresi 1 saat engeller.
- Güvenlik güncellemeleri kendiliğinden kurulur; gerekirse sunucu 04:00'te (TR) yeniden başlar.

## Telegram ve satın alma bildirimleri
- Kurulum (bir kez, sunucuda): `sudo harfingo-telegram-kur` — BotFather token'ı sorulur, `/etc/harfingo/telegram.env` (yalnızca root) içine yazılır.
- `/v1/play/rtdn`: Google Play gerçek zamanlı bildirimleri (Pub/Sub push, OIDC ile doğrulanır) → Telegram + `/var/lib/harfingo/satislar.jsonl`.
- `harfingo-izle` (5 dk): servis/HTTPS/disk kontrolü; sorun başlayınca ve bitince Telegram'a yazar.
- `harfingo-ozet` (her gün 09:00 TR): dünkü satışlar, sunucuya bağlanan cihazlar, disk durumu.

## Günün Şehri: her gün yeni bulmaca
- `tools/gunluk.py` uygulamadaki gün→il hesabını taklit eder; sırası 2-8 gün sonra gelecek iller için o ilin kelimelerinden yeni kolay/orta/zor bulmaca üretir (`/var/lib/harfingo-icerik/gunluk.json`).
- `harfingo-gunluk` her gece 03:20 (TR) çalışır, yeni içeriği yayına alır ve Telegram'a bildirir.
- Yayınlanan içerik = `icerik/levels.json` (taban) + üretilen bulmacalar; her zaman `dogrula.py`'den geçer.

## Firebase (salt okunur)
- Servis hesabı `harfingo-sunucu` (Cloud Datastore Viewer + Firebase Authentication Viewer). Anahtar: `sudo harfingo-anahtar-kur` ile `/etc/harfingo/gcp.json` (yalnızca root).
- Günlük özete oyuncu sayıları, haftalık lig ve aylık sezon ilk 10'u eklenir; `harfingo-yedek` her gece 03:40 (TR) sıralamaları `/var/backups/harfingo/` altına yedekler (30 gün).

## Uygulama ayarları ve bildirimler (1.2.0+)
- `icerik/ayarlar.json` → `/v1/ayarlar`: duyuru kartı, altın etkinliği (çarpan + bitiş), reklam sıklığı, günlük ödüllü reklam hakkı, satın alma doğrulamasını acil kapatma, güncelleme uyarısı (en düşük / önerilen sürüm kodu), değerlendirme isteği. `tools/ayar_dogrula.py` ile denetlenir.
- `levels.json` içine isteğe bağlı `wordle` (4-8 harf) ve `duello` (5-6 harf) kelime listeleri eklenebilir (en az 200, hepsi sözlükte).
- `sudo harfingo-bildir "Başlık" "Metin"`: tüm oyunculara bildirim (FCM "herkes" konusu).

## Telegram kontrol paneli (harfingo-bot)
- Yalnızca kayıtlı sohbetten gelen komutlar; kalıcı her işlem "✅ Onayla" düğmesi ister.
- /durum, /ozet, /bildir, /duyuru, /duyurukaldir, /etkinlik, /etkinlikbitir, /reklam, /dogrulama, /alpha.
- Telegram'dan verilen ayarlar `/var/lib/harfingo-icerik/ayarlar_ek.json` içinde tutulur ve GitHub'daki `ayarlar.json`'ın üstüne yazılır.
- Çökme oranı ve hata kümeleri (Play Developer Reporting API) günlük özete eklenir; gece yedeği Telegram'a belge olarak da gönderilir.

## Yedekten geri yükleme
Yedekler iki yerde durur: sunucuda `/var/backups/harfingo/` ve (sunucu dışı kopya) Telegram sohbetinde belge olarak.
- **Oyuncu verisi (Firestore)**, her gece: `firestore-AAAAGGSS.json.gz`. Firestore yönetici araçlarıyla ya da `sunucu/tools/firebase.py` ile geri yazılır (Claude'a "şu yedeği geri yükle" demen yeterli).
- **Sunucu durumu**, pazar geceleri: `sunucu-durum-AAAAGGSS.tar.gz`. Pano geçmişi, otomasyon ayarları, Instagram paylaşım kaydı ve bot durumu içerir. Yeni ya da bozulan sunucuda:
  ```
  sudo systemctl stop harfingo-nabiz harfingo-bot
  sudo tar xzf sunucu-durum-AAAAGGSS.tar.gz -C /
  sudo systemctl start harfingo-nabiz harfingo-bot
  ```
- Şifreler ve anahtarlar (`/etc/harfingo`) bilerek yedeklenmez; yeni sunucuda `harfingo-*-kur` yardımcılarıyla yeniden girilir.
- Elle hemen durum paketi almak için: `sudo /opt/harfingo/venv/bin/python /usr/local/sbin/harfingo-yedek --durum`

## Veritabanı ve Instagram bileşenleri (PostgreSQL)
Ayrıntı: `harfingo/README.md`. `update.sh` PostgreSQL'i kurar, `harfingo` veritabanını açar ve göçleri uygular.
Instagram içeriği, paylaşım kararları, yorumlar, cevap denemeleri ve metrikler `ig` şemasında; oyun içeriği (iller, kelimeler,
bulmacalar) `oyun` şemasında; oyuncu ilerlemesi, bulut kaydı özeti, satın alma, ödül ve davetler `oyuncu`, huni `buyume` şemasında.
Şu an **gölge modda**: veri toplanır ve karar verilir ama paylaşımı hâlâ `harfingo-igyayin` yapar. Her gece 23:30'da
Telegram'a karşılaştırma raporu gelir. Yedek: her gece `pg_dump` → `/var/backups/harfingo/db/` (14 gün).
