# harfingo — sunucu bileşenleri (PostgreSQL)

Tek sunucuda **modüler monolit**: her bileşen kendi tablolarının sahibidir, diğerleriyle yalnızca kendi
fonksiyonları ve veritabanı görünümleri üzerinden konuşur. Dış sistemler (Instagram, Telegram) `dis/` altındaki
adaptörlerin arkasındadır; birini değiştirmek diğer bileşenlere dokunmaz.

```
 GitHub (gelen kutusu)                 PostgreSQL  (şema: ig)
 gunN/gun.json            ─┐
 instagram/gunler/*.txt    ├─► icerik ──► bulmaca
 instagram/plan-*.json     │   planlama ─► paylasim, onay
 instagram/onay-ek.json   ─┘
                                yayin ───► yayin_denemesi ──► dis/instagram (canlı) | gölge (hiçbir şey paylaşmaz)
 Instagram (okuma) ───────────► etkilesim ► medya, kullanici, yorum, deneme
                                analitik ─► medya_metrik, hesap_metrik  (zaman serisi)
                                golge ────► eski sistemle karşılaştırma raporu (Telegram, her gece)

 sunucu/icerik/levels.json ─┐
 /var/lib/harfingo-icerik/  ├─► oyun ────► il, kelime, bulmaca, bulmaca_kelime  (şema: oyun)
   gunluk.json             ─┘              └─► levels.json'u veritabanından aynen üretir (gölge doğrulama)
 /var/lib/harfingo/*.db (SQLite) ─► oyuncu ► durum, durum_gunluk, kayit, satin_alma, odul_*, davet  (şema: oyuncu)
                                            buyume.huni  (şema: buyume)
```

| Klasör | Sorumluluk |
|---|---|
| `icerik/paket.py` | Depodaki haftalık paketi ayrıştırır (yan etkisiz). |
| `icerik/ice_aktar.py` | Paketi veritabanına yazar; idempotent. Paketten çıkan gelecek paylaşımlar iptal olur. |
| `yayin/motor.py` | Saati gelen onaylı paylaşımı seçer; durum makinesi `ig.yayin_denemesi`'nde. |
| `yayin/adaptor.py` | `GolgeYayinci` (kaydeder, paylaşmaz) · `InstagramYayinci` (canlı). |
| `etkilesim/toplayici.py` | Gönderi, yorum ve metrikleri çeker (yalnızca okuma; yorum sayısı değişmeyen gönderiye istek atmaz, metrik saatte bir). |
| `etkilesim/degerlendir.py` | Yorumu bulmacaya göre sınıflar: doğru / yakın / yanlış / diğer (+ aynı günün story sorusu). |
| `etkilesim/sorgular.py` | İlk bilenler, haftanın şampiyonları, seri, format performansı — hepsi SQL. |
| `golge/karsilastir.py` | Yeni kararlar ↔ eski sistem (`ig_yayin.json`, `ig_oto.json`). |
| `oyun/kaynak.py` · `oyun/ice_aktar.py` | levels.json ve gece üretilen Günün Şehri bulmacalarını aktarır; kaynak değişmediyse iş yapmaz. Üretilen setlerin tarihçesi veritabanında kalır. |
| `oyun/disa_aktar.py` | levels.json gövdesini veritabanından üretir; eski hattın çıktısıyla bayt bayt aynı olduğu her gece doğrulanır. |
| `oyun/sorgular.py` | Kelime nerede kullanılmış, harf seti tekrar mı, il özeti, sözlükte olmayan ızgara kelimeleri. |
| `oyuncu/ayna.py` | İçerik servisinin SQLite dosyalarını yalnızca okuyarak yansıtır; bulut kaydının oyun verisi kopyalanmaz. O gün oynayanların ilerlemesi günlük tarihçe olarak birikir. |
| `migrations/NNN_*.sql` | Şema göçleri; uygulanmış dosya değiştirilmez, yeni dosya eklenir. |

## Neden git hâlâ var?
Haftalık içerik görevi buluttan çalışır ve sunucuya doğrudan ulaşamaz; tek kanalı GitHub'dır. Depo bu yüzden bir
**gelen kutusu**: görev paketi koyar, sunucu 10 dakikada bir içe aktarır. Kararlar (ne zaman, ne paylaşıldı, kim bildi)
yalnızca veritabanındadır.

## Sunucuda
`update.sh` PostgreSQL'i kurar, `harfingo` rolünü ve veritabanını açar, göçleri `harfingo` kullanıcısıyla uygular.

| Birim | Ne zaman | Ne yapar |
|---|---|---|
| `harfingo-ig.timer` | 10 dk'da bir | içe aktar → yayın kararı (gölge) → topla → değerlendir |
| `harfingo-ig-rapor.timer` | 23:30 TR | gölge karşılaştırma raporu Telegram'a |
| `harfingo-db-yedek.timer` | 03:50 TR | `pg_dump` → `/var/backups/harfingo/db/` (14 gün) |

Servisler yetkisiz `harfingo` kullanıcısıyla, salt okunur dosya sistemiyle çalışır; gizli dosyalar başlarken
`/run/harfingo-ig`'ye kopyalanır ve servis bitince silinir.

Elle: `sudo -u harfingo env PYTHONPATH=/opt/harfingo/repo/sunucu /opt/harfingo/venv/bin/python -m harfingo durum`
(komutlar: `goc`, `ice-aktar`, `tur`, `rapor [GÜN] [--yazdir]`, `durum`, `oyun-aktar [--zorla]`, `oyun-karsilastir`,
`kelime KELİME`).

## Geçiş planı
1. **Gölge (şimdi):** yeni yapı veriyi toplar ve yayın kararı verir ama paylaşmaz; eski sistem paylaşmaya devam eder.
   Her gece rapor: yayın kararları ve story ilk bileni eski sistemle aynı mı?
2. **Okuma devri:** raporlar birkaç gün temiz gelince sabah story'sindeki "dünün ilk bilenleri" ve pazartesi
   şampiyonları veritabanından okunur (Instagram'a tekrar tekrar gitmeye gerek kalmaz).
3. **Yayın devri:** `InstagramYayinci`'ye ilk bilen bandı eklenir, `HARFINGO_IG_MOD=canli` açılır, `harfingo-igyayin`
   kapatılır. Yorum cevapları da aynı şekilde `etkilesim`'e taşınır.
4. **Oyun içeriği (gölgede):** veritabanı levels.json'u aynen üretiyor. Sonraki adım: gece bulmaca üreticisi
   (`tools/gunluk.py`) veritabanına yazar ve "kullanılmış harf seti" kontrolünü oradan yapar; yayın veritabanından olur.
5. **Oyuncu verisi (gölgede, ayna):** içerik servisi hâlâ SQLite'a yazıyor. Sonraki adım: servis doğrudan PostgreSQL'e
   yazar (önce ödül/davet — para değeri olan işlemler tek işlemde ve kilitle), SQLite dosyaları emekliye ayrılır.
6. **Firebase oyuncuları:** `players`/`names` koleksiyonlarının günlük kopyası (asıl kaynak Firebase'de kalır).

## Test
```
HARFINGO_TEST_DB='host=/var/tmp/pgtest dbname=postgres' python -m pytest sunucu/harfingo/testler -q
```
Testler geçici bir veritabanı açar, gerçek depo içeriğini aktarır, sahte bir Instagram ile yorum/ilk bilen/şampiyon
hesaplarını ve gölge karşılaştırmayı doğrular.
