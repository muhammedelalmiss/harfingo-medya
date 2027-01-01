# Harfingo Instagram paylaşım günlüğü

Her gün sonuna ekle: tarih, tür, saat, konu, kullanılan il plakaları, Günün Sorusu cevabı. Aynı soruyu/şehri 30 gün içinde tekrarlama.

## 2026-12-08 (gün1) — sıraya kondu
- 09:00 story · Günün Sorusu story: Nevşehir (50), "Peri _______" → cevap BACALARI (akşam story'de açıklanacaktı; 2. gün sabah story'sinde açıkla)
- 12:30 post · Tanışın: Harfingo (34, 50, 63, 61, 20, 65)
- 15:00 story · Test oyuncusu çağrısı (DM: TEST)
- 19:30 reels · Tanıtım videosu (34 sn)
- 21:00 post · Günün Sorusu 1: İstanbul (34) → cevap GALATA (2. gün story'sinde açıkla)

## Hazır plan (Buffer'da "PLAN YYYY-AA-GG gunN" fikirleri olarak duruyor; günlük görev bunları sıraya koyar)
- 2026-12-09 gun2: Mardin kapak (47,21,63,27,56,72) · story test çağrısı · Reels TARAKS (TARAK, KART, SAAT) · Soru 2 Trabzon (61) SÜMELA
- 2026-12-10 gun3: Nasıl oynanır (34,6,35,16,7,1) · story soru Ankara (6) ANITKABİR · Reels ELMASK (ELMAS, MASKE, SELAM) · Soru 3 Denizli (20) PAMUKKALE
- 2026-12-11 gun4: Karadeniz (53,61,8,52,28,55) · story bölge sorusu · Reels KİTAPL (KİTAP, KALP, TAKİP) · Soru 4 Şanlıurfa (63) GÖBEKLİTEPE
- 2026-12-12 gun5: Ege (35,48,9,20,45,10) · story test çağrısı · Reels DENİZR (DENİZ, DERİN, ZİNDE) · Soru 5 Van (65) AKDAMAR
- 2026-12-13 gun6: 81 il 81 kart (17,26,2,6,7,47) · story soru Eskişehir (26) ODUNPAZARI · Reels ORMANK (ORMAN, KORNA, ROMAN) · Soru 6 Çanakkale (17) TRUVA
- 2026-12-14 gun7: Akdeniz (7,33,31,1,80,32) · story haftalık özet · Reels KALEMT (KALEM, METAL, TEK) · Soru 7 Adıyaman (2) NEMRUT → 2026-12-15 sabah story'sinde NEMRUT cevabını açıkla

## 2026-12-11 — v2: zor sorular ve yeni şablonlar (kullanıcı isteği: daha özenli, sorular çok zor)
Yeni şablonlar tools/v2.py (hard, hardstory, answer, info, cover2, challenge2). gun4–gun7 baştan üretildi; her klasörde gun.json var.
- 2026-12-11 gun4: Karadeniz kapak · story bölge sorusu · Reels ZOR KMSAEİR (SERAMİK, MERAK, MASKE, MİRAS, KİMSE) · Soru 4 Şanlıurfa (63) HARRAN
- 2026-12-12 gun5: sabah HARRAN · Ege kapak · story test çağrısı (/test) · Reels ZOR DSKİAER (KARİDES, DAİRE, KADER, SİRKE, ADRES) · Soru 5 Van (65) İNCİ KEFALİ
- 2026-12-13 gun6: sabah İNCİ KEFALİ · 81 il 81 kart · story zor soru Eskişehir (26) LÜLETAŞI · Reels ZOR NTEKSAE (KESTANE, TEKNE, ANKET, KETEN, KENT) · Soru 6 Çanakkale (17) SCHLIEMANN
- 2026-12-14 gun7: sabah SCHLIEMANN + LÜLETAŞI · Akdeniz kapak · story haftalık özet · Reels ZOR RAYNIPA (PANAYIR, AYRAN, PINAR, YARIN, AYNA) · Soru 7 Adıyaman (2) SEVERUS → 2026-12-15 sabah story'sinde SEVERUS (Cendere Köprüsü, Septimius Severus) cevabını açıkla
Kullanılmayan eski cevaplar (GÖBEKLİTEPE, AKDAMAR, TRUVA, ODUNPAZARI, NEMRUT) ileride zor sorulara dönüştürülebilir.

## 2026-12-11 — Plan değişikliği (kullanıcı: sadece Reels ve sorular; amaç etkileşim, takipçi, beğeni, izlenme)
Kapak gönderileri ve bilgi story'leri kaldırıldı. Günlük düzen: 09:00 answer story · 12:30 cityguess Reels (Şehri bil) · 15:00 hardstory · 19:30 challenge2 Reels · 21:00 hard post.
- 11 Ara: Şehri bil KARS · story sorusu Rize ZİHNİ DERİN
- 12 Ara: Şehri bil BOLU · story sorusu İzmir PARŞÖMEN (sabah: HARRAN + ZİHNİ DERİN)
- 13 Ara: Şehri bil GAZİANTEP · story sorusu Eskişehir LÜLETAŞI (sabah: İNCİ KEFALİ + PARŞÖMEN)
- 14 Ara: Şehri bil AMASYA · story sorusu Antalya YANARTAŞ (sabah: SCHLIEMANN + LÜLETAŞI)
→ 15 Ara sabah story'si: SEVERUS (Adıyaman, Cendere Köprüsü) + YANARTAŞ (Antalya, Çıralı)
- Test oyuncusu çağrısı: her sabah cevap story'sinde turkuaz şerit (v2 answer, test:true varsayılan) + tüm story'lerde /test bağlantı çıkartması.

## 2026-12-11 — Reels sesli
Kullanıcı isteği: her Reels sesli olacak. tools/ses.py telifsiz müziği ve efektleri (pop, tik, whoosh, zil, final) kendisi sentezliyor; v2.challenge2/cityguess otomatik kullanıyor, make_day sessiz Reels çıkarsa hata veriyor. gun5–7 Reels sesli yeniden üretildi, 12 Aralık Buffer videoları değiştirildi.

## 2026-12-11 — Instagram yorum cevapları + haftanın şampiyonları
Kullanıcı şablonları bir kez onayladı ("bir kez onay veririm"). sunucu/tools/ig_oto.py: 10 dk da bir son 3 günün yorumlarına şablon cevap; pazartesi 09:00 önizleme, 09:30 şampiyonlar story (Caddy /ig/*). Aç/kapat: /otomasyon ig_yorum, ig_sampiyon.

## 2026-12-11 — Paylaşımlar Buffer yerine sunucudan
Kullanıcı onayı ("geçelim"). sunucu/bin/harfingo-igyayin (her dakika): onaylı günlerin (Telegram haftalık onayı ya da instagram/onay-ek.json) paylaşımlarını saati gelince Graph API ile yayınlar. 13 Aralıktan itibaren; 11-12 Aralık Buffer da kaldı. Haftalık görev performansı /v1/instagram/istatistik?k=... adresinden okur.

## 2026-12-11 — Güvenlik nöbetçisi + AdMob alarmı
Kullanıcı onayı ("yapalım ... başla"). harfingo-guvenlik: SSH girişi anında, SSH saldırısı/çok engel/HTTP seli alarmı; fail2ban: harfingo-sel (600/dk → 10 dk), sshd sıkı (6/10dk → 2s), recidive (1 hafta). /guvenlik komutu, haftalık rapora güvenlik satırı. Sabah özetine 3+ gündür girmeyen test oyuncuları. Nabız 3 saatte bir AdMob olağandışı tıklama kontrolü.

## 2026-12-12 — BUL BAKALIM serisi (cevapsız Reels)
Kullanıcı isteği: Reels cevabı vermesin, herkes yorum yazsın, seri olsun, sesli olsun, sunucuya öğretilsin. tools/seri.py: bb_harf, bb_emoji, bb_eksik, bb_sehir (yeni efektler: swap, kalp, flip). Cevap bir sonraki bölümün başında ("dun"). Sunucu "🎯 BUL BAKALIM #N" açıklamasından bölümü tanır; doğruya ✅ (cevabı söylemeden), yanlışa ipucu (24 saat). Şampiyonlar story de serinin doğrularını sayar. Haftalık görev 12:30 ve 19:30 Reels için seriyi üretir. BUL BAKALIM bölüm numarası: henüz yayınlanmadı (ilk bölüm #1).

- BUL BAKALIM yayın planı: #1 ZEUGMA (13 Ara 12:30, bb_harf), #2 ISPARTA (13 Ara 19:30, bb_emoji), #3 SAKLA SAMANI GELİR ZAMANI (14 Ara 12:30, bb_eksik), #4 MARDİN (14 Ara 19:30, bb_sehir). 15 Aralık ilk bölümü #5 olacak ve "dun": {"no": 4, "answer": "MARDİN"} içermeli.

## 2026-12-12 — Oyuncu listesi
Kullanıcı: "2 yeni oyuncu" bildirimleri yanlış görünüyor, panoda oyuncuları ad/seviye ile görmek istiyor. sunucu/tools/oyuncular.py: Firebase hesabı + players (ad, seviye, puan, updatedAt) + names. Yeni oyuncu bildirimi artık hesap açılınca değil, oyuncu ad seçince (ad ve iliyle). Panoya Oyuncular tablosu, /oyuncular komutu.

## 2026-12-12 — Davet hunisi
Test sayfası düğmeleri /git/{grup,test,indir} üzerinden sayılıyor (huni.db, davet kodu ?d=). /davet artık kişiye özel kodlu link veriyor; /huni komutu ve haftalık raporda huni satırı. Sayfaya "2-3 dakika bekle" uyarısı eklendi.

## 2026-12-13 — Hafta planı 14–20 Aralık (plan-2026-12-14.json, Telegram onayı bekliyor)
Geçen hafta performansı: istatistik adresi bu çalışmada okunamadı (WebFetch izni zaman aşımına uğradı), sayı yok. BUL BAKALIM #1–#2 13 Ara'da (Buffer) yayınlandı; karşılaştırılacak veri henüz yok. Bu yüzden 4 format eşit dağıtıldı (her biri 3 kez), hashtag setleri korundu.
Deney: bb_emoji ve bb_harf açıklamalarına videoda olmayan küçük ek ipucu cümlesi kondu (ör. #6 "emojilerden biri adını bu şehirden almış olabilir"); gelecek hafta yorum sayısını #2 (ek ipucusuz) ile karşılaştır. Açıklamalardaki çağrıya "İlk bilen yarın sabah story'de 🥇" eklendi.
- 2026-12-14 gun7: (önceden hazır, onaylı, Buffer) BB #3 SAKLA SAMANI GELİR ZAMANI · story YANARTAŞ (7) · BB #4 MARDİN · Soru 7 SEVERUS (2)
- 2026-12-15 gun8: sabah SEVERUS + YANARTAŞ · BB #5 bb_harf SAGALASSOS · story Kastamonu (37) SİYEZ · BB #6 bb_emoji GİRESUN (🌰🍒🏝️) · Soru 8 Kayseri (38) KÜLTEPE
- 2026-12-16 gun9: sabah KÜLTEPE + SİYEZ · BB #7 bb_eksik ÜZÜM ÜZÜME BAKA BAKA KARARIR · story Uşak (64) KARUN · BB #8 bb_sehir MALATYA (44) · Soru 9 Çorum (19) ALACAHÖYÜK
- 2026-12-17 gun10: sabah ALACAHÖYÜK + KARUN · BB #9 bb_emoji AĞZI KULAKLARINDA (👄👂😁) · story Ardahan (75) ÇILDIR · BB #10 bb_harf HÖŞMERİM · Soru 10 Sinop (57) DİOJEN
- 2026-12-18 gun11: sabah DİOJEN + ÇILDIR · BB #11 bb_sehir KARABÜK (78) · story Bilecik (11) SÖĞÜT · BB #12 bb_eksik ATEŞ DÜŞTÜĞÜ YERİ YAKAR · Soru 11 Bitlis (13) AHLAT
- 2026-12-19 gun12: sabah AHLAT + SÖĞÜT · BB #13 bb_harf HASANKEYF · story Zonguldak (67) UZUN MEHMET · BB #14 bb_emoji EDİRNE (🤼🧼🕌) · Soru 12 Kütahya (43) AİZANOİ
- 2026-12-20 gun13: sabah AİZANOİ + UZUN MEHMET · BB #15 bb_eksik KILI KIRK YARMAK · story Tekirdağ (59) RAKOCZİ · BB #16 bb_sehir KAHRAMANMARAŞ (46) · Soru 13 Kırşehir (40) CACABEY (haftanın en zoru)
→ 21 Aralık sabah story'si: CACABEY (40, Cacabey Gökbilim Medresesi) + RAKOCZİ (59, Rakoczi Müzesi). Sonraki BUL BAKALIM #17, "dun": {"no": 16, "answer": "KAHRAMANMARAŞ"}. Günün Sorusu 14'ten devam.

## 2026-12-14 — Yazılım mimarisi: PostgreSQL + modüler Instagram bileşenleri (gölge mod)
Kullanıcı isteği: büyüyen veri için yönetilebilir, bileşenlere ayrılmış yapı ve veritabanı. Seçimler: PostgreSQL, önce Instagram, gölge modda kademeli geçiş.
sunucu/harfingo/: icerik (bulmaca), planlama (paylasim, onay), yayin (motor + adaptör), etkilesim (medya, yorum, deneme, ilk bilen/şampiyon/seri SQL), analitik (metrik zaman serisi), golge (eski sistemle karşılaştırma). Git içerik için "gelen kutusu" olarak kalır; sunucu 10 dk'da bir içe aktarır.
Gölge modda hiçbir şey paylaşılmaz; paylaşım ve yorum cevapları eski sistemde. Her gece 23:30 Telegram'a karşılaştırma raporu. Haftalık içerik görevi değişmedi.

## 2026-12-14 — Oyun içeriği ve oyuncu verisi de veritabanında (gölge)
Kullanıcı: oyuncular, sorular, kelimeler de tutulsun; "bana sormadan onaylayabilirsin".
- oyun şeması: 81 il, 2801 kelime (2339'u sözlükte), 2184 bulmaca (1800 seviye, 243 Günün Şehri, 120 günlük + gece üretilenler), 30795 kelime-bulmaca bağı. Veritabanından üretilen levels.json eski hattınkiyle bayt bayt aynı (testli); her gece raporda doğrulanıyor. Gece üretilen Günün Şehri setlerinin tarihçesi artık kaybolmuyor.
- oyuncu/buyume şemaları: içerik servisinin SQLite dosyalarının salt okunur aynası (durum, kayıt özeti — oyun verisi kopyalanmaz —, satın alma, ödül kodları, davetler, huni) + o gün oynayanların günlük ilerleme tarihçesi.
- Yayın hâlâ eski hatta: levels.json'u gunluk.py birlestir yayınlıyor, servis SQLite'a yazıyor.
Not: 18 Aralık oyundaki Günün Şehri KARABÜK, aynı gün Instagram BUL BAKALIM #11'in cevabı da KARABÜK (oyuncular için ipucu; sorun değil ama ileride bilinçli eşleştirme fikri).

## 2026-12-14 — Şifreli sunucu dışı yedek + zorluk ayarı
- Yedek: her gece "kritik paket" (oyuncu ilerlemesi, bulut kayıtları, ödül/davet, satın alma SQLite'ları, satış kaydı, içerik/bot durumu, PostgreSQL dökümü). Daha önce bu SQLite'lar haftada bir yedekleniyordu. Telegram'a giden TÜM yedekler artık açık anahtarla şifreli (.hfy, RSA-4096 + AES-256-GCM). Açık anahtar: sunucu/yedek-acik-anahtar.pem; özel anahtar yalnızca kullanıcıda (sunucuda/depoda yok). Açma: sunucu/tools/yedek_coz.py. Geri yükleme yerelde denendi (2184 bulmaca, 2801 kelime, 40 paylaşım eksiksiz).
- Zorluk ayarı: sorgular.zorluk_onerisi (format başına son 28 gün bilme oranı, hedef %10–40, en az 5 deneyen). Gece raporunda "🎚 Zorluk" satırı; /v1/instagram/istatistik yanıtında "veritabani" alanı; haftalık görev bu öneriye göre zorluğu bir kademe ayarlıyor (görev talimatı güncellendi).
- Denenip vazgeçilen: istatistikleri herkese açık GitHub dalına gönderme (veri sızıntısı riski, güvenlik kontrolü durdurdu). Haftalık görevin istatistik adresini okuyabilmesi hâlâ açık sorun (WebFetch izni gece onaylanamıyor).

## 2026-12-14 — İstatistikler haftalık göreve şifreli dal ile (kullanıcı onayı: "onaylıyorum")
Sunucu her gün 13:10 ve pazar 20:30'da özet istatistikleri (yalnızca sayılar; kullanıcı adı ve cevap yok) sunucu/veri-acik-anahtar.pem ile şifreleyip harfingo-medya'nın sunucu-veri dalına koyar (istatistik.json.hfy). Açma anahtarı yalnızca haftalık görevin talimatında. Yazma için sunucunun deploy key'i (/etc/harfingo/github-yaz) — açık kısmı Telegram'a gider, kullanıcı GitHub'a "Allow write access" ile bir kez ekler; eklenene kadar gönderim sessizce atlanır.

## 2026-12-14 — Oyuncu tutma raporu + oyunla eşleşme
- harfingo/oyuncu/analiz.py: geri dönüş (ilk günü d olanların d+1 ve d+7'de oynama oranı), kayıp riski (3–14 gündür girmeyen), bırakılan yerler (3+ gündür girmeyenlerin il/seviyesi), haftalık aktiflik. Her pazartesi 10:05 Telegram'a (harfingo-oyuncu-rapor.timer). Yalnızca okur; oyunculara bir şey göndermez. Tarihçe 14.12'den başladığı için 7. gün oranı ~21.12'den sonra ölçülür.
- tools/gunluk.py takvim: oyunun Günün Şehri takvimi. Haftalık görev: bb_sehir cevabı o günün oyun şehri olmasın; Günün Sorusu açıklamasına "🎮 Bugün Harfingo'da Günün Şehri: <İl>!" satırı (cevabı ele vermiyorsa).
- Önümüzdeki hafta oyun takvimi: 21 Sivas · 22 Erzurum · 23 Kırıkkale · 24 Kayseri · 25 Amasya · 26 Niğde · 27 Çankırı.

## 2026-12-14 — Sözlüğe 81 il adı (içerik sürümü 202612141132)
Bulgu: ızgarada geçen ama sözlükte olmayan 462 kelimenin hepsi "şehir kelimesi" (yer adı/yöresel ürün; kendi ilinin bulmacasında +10 altın). Başka ilin bulmacasında yazılınca "yanlış" sayılıyordu — Konya bulmacasında KARS yazan oyuncu ses+kombo kaybı yaşıyordu. Karar (ılımlı): yalnızca 78 il adı (AYDIN, ORDU, TOKAT zaten vardı) sözlüğe eklendi → her bulmacada bonus kelime olarak kabul. 29 il 317 bulmaca-kelime çiftinde yazılabiliyor (KARS 128, VAN 44, RİZE 31...). İlçe/ürün adları (URLA, MESİR...) şehir kelimesi olarak kalır. Kelime Tahmin cevap havuzu değişmez (uygulama içi sözlüğü kullanır). Doğrulayıcıdan geçti; gece üreticisi sorunsuz.

## 2026-12-14 — İller ligi + hafta sonu telafisi + yılbaşı notu
- İller ligi (tools/iller_ligi.py): pazartesi lig duyurusu artık "İller liginde zirve: <İl>" de söylüyor; Telegram'a ilk 5 il (toplam haftalık puan, oyuncu sayısı). Memleket: oyuncu nabzındaki il, yoksa players/{uid}.plate.
- Hata düzeltmesi: hafta sonu 2x, cuma 18:00'de daha güçlü bir etkinlik (yılbaşı 3x, 31 Ara–1 Oca) açıksa atlanıyordu → 2–3 Ocak hafta sonu bonussuz kalacaktı. ozelgun (her sabah 08:00) cumartesi/pazar 2x yoksa pazara kadar açıyor.
- YILBAŞI NOTU (28 Ara–3 Oca haftasını hazırlayan görev için): 31 Aralık ve 1 Ocak'ta oyunda 3x altın, 2–3 Ocak'ta 2x. 31 Aralık'ın iki BUL BAKALIM bölümünden biri yılbaşı temalı olsun (ör. bb_emoji ya da bb_eksik; Türkiye'ye özgü yılbaşı gelenekleri, bilgiler doğrulanmış), 31 Aralık ve 1 Ocak açıklamalarında "Yılbaşında oyunda 3x altın! 🎆" yaz; 2–3 Ocak için "Hafta sonu oyunda 2x altın!".

## 2026-12-14 — Bölüm zorluk ölçümü (sunucu hazır; uygulama PR'ı bekliyor)
Sunucu: POST /v1/oyun/olay (toplu, istek başına ≤50 olay, ≤32 KB, oyuncu başına saatte ≤600) → oyun.bolum_olay; oyun.bolum_istatistik görünümü (başlayan/bitiren/bırakan, bitirme oranı, medyan süre, ort. ipucu/yanlış). Pazartesi oyuncu raporuna "🧗 En zor bölümler" (28 gün, ≥5 başlayan). Uygulama tarafı harfingo-flutter'da PR olarak; birleştirilip yayınlanınca veri akmaya başlar.

## 2026-12-14 — Yayın devrine hazırlık (gölgede)
- etkilesim/cevaplayici.py: yorum cevapları eski ig_oto kurallarıyla (ilk/doğru/seri/BB/story/yakın/ipucu süresi/kişi başına tek cevap/bağlantı); kalıplar ig_oto'dan. Gölgede ig.cevap'a karar yazılır; gece raporu "💬 Yorumlar" satırında eski sistemin işlediği yorumlarla karşılaştırır.
- etkilesim/sampiyon.py: pazartesi şampiyon listesi veritabanından; gece raporunda eskisiyle karşılaştırma (🏆).
- yayin: sabah cevap story'si için ilk bilenler veritabanından; gölgede karar kaydında, canlıda eski çizim koduyla görsele.
- Devir: HARFINGO_IG_MOD=canli (paylaşım) ve HARFINGO_IG_CEVAP=canli (cevap+şampiyon), eski harfingo-igyayin ve nabızdaki ig_oto kapatılır (/otomasyon). Canlıda harfingo-ig servisinin /var/lib/harfingo-ig'ye yazabilmesi gerekir (ReadWritePaths).
- Hata düzeltmesi: otomasyon duyuruları (lig/sezon/bayram) sunucu katmanına yazılıp süresi bitince de depodaki duyuruyu (Instagram "BUL BAKALIM" duyurusu, 31.12'ye kadar) kalıcı olarak örtüyordu. update.sh artık süresi geçmiş otomatik duyuruyu atlıyor; /duyurukaldir (bitişsiz) korunuyor.

## 2026-12-14 — İçerik: tur bölümlerinde tekrar azaltıldı (kullanıcı onayı "alalım")
tools/tekrar_azalt.py (tavan 6): 505/1800 bölüm yeniden üretildi; kimlik, sıra, şehir kelimesi, harf sayısı korundu, il adları ızgaraya girmedi. 81 başlangıç ortalaması: en sık kelime tekrarı 25.9 → 10.1, aynı harf setli bölüm 46.8 → 12.0, ilk 100 bölümde 4+ kez geçen 16.8 → 7.0, farklı kelime 1342 → 1507. Sıradaki: nadir/saçma kelimeleri ayıklama + baştan sona kademeli zorluk.

## 2026-12-20 — Hafta planı 21–27 Aralık (plan-2026-12-21.json, Telegram onayı bekliyor)
### Geçen hafta performansı (14–20 Ara; şifreli istatistik, olusturuldu 20.12 20:30)
- BUL BAKALIM ort. yorum/beğeni: bb_emoji 9.7/4.3 (#6, #9, #14) · bb_eksik 5.5/3.3 (#3, #7, #12, #15) · bb_harf 4.7/6.0 (#5, #10, #13) · bb_sehir 3.3/1.0 (#4, #8, #11, #16). Kaydetme/paylaşım/izlenme verisi gelmiyor (null).
- En iyi: #7 ÜZÜM ÜZÜME... (14 yorum, 7 beğeni), #14 EDİRNE (14 yorum, 5 beğeni). En zayıf: #11 KARABÜK ve #15 KILI KIRK YARMAK (2 yorum, 2 beğeni); #16 yayından 4 saat sonra 0/0.
- Sunucu paylaşımları (bilgi): Akşam Yarışı tanıtım Reels 1 beğeni/0 yorum; Sıfırıncı Hat 1–2: 4 ve 3 beğeni, 0 yorum.
- Takipçi: 38 (14.12) → 45 (20.12), +7.
- Bilme oranı (28 gün): bb_eksik 10/10 %100 · bb_sehir 5/5 %100 · bb_harf 11/15 %73 · bb_emoji 14/21 %67 → hepsi "zorlaştır"; story sorusu 0/48 %0 → "kolaylaştır". En çok bilinen: #2 ISPARTA (8 deneyen, 7 bilen) ve #7 ÜZÜM ÜZÜME BAKA BAKA KARARIR (7/7); en az: #6 GİRESUN (4/2) ve #14 EDİRNE (6/3). Story: 13 Ara LÜLETAŞI 16 deneyen, 0 bilen.
### Bu hafta değişenler
- Format dağılımı (14 bölüm): bb_emoji 5, bb_harf 4, bb_eksik 3, bb_sehir 2 (önce 3/3/4/4 civarı).
- Zorluk ayarı: bb_eksik daha az açık harf (%27–30, önce ~%35–40) ve daha az bilinen atasözü/deyim; bb_harf 7–10 harfli, daha az bilinen kelime (KAYMAKLI, TELKARİ, ÇATALHÖYÜK, LÜLEBURGAZ); bb_emoji daha dolaylı emojiler (ör. 🧵🌰🔪, 🍇🍬😢); bb_sehir ipuçları daha az belirgin. Story sorusu kolaylaştı: daha bilinen cevaplar, 1. ipucu ili ve yerin türünü açıkça söylüyor.
- Deney (bb_sehir, en zayıf): açıklamaya tek değişiklik olarak "Bu ili bilen bir arkadaşını etiketle 👀" çağrısı. Gelecek hafta #22/#27 yorumlarını #4/#8/#11/#16 ortalaması (3.3) ile karşılaştır.
- Hashtag: bb_sehir'de #81il yerine #türkiye #gezi; diğer setler korundu (hashtag bazında veri yok).
- 19:30 açıklamalarına "🎮 Bugün Harfingo'da Günün Şehri: <İl>!" satırı.
### Günler
- 2026-12-21 gun14 (oyun: Sivas): sabah RAKOCZİ (59) · BB #17 bb_emoji KULAK MİSAFİRİ (👂🚪🧳) · story Sivas (58) DİVRİĞİ · BB #18 bb_harf KAYMAKLI (YKAMILAK)
- 2026-12-22 gun15 (Erzurum): sabah DİVRİĞİ · BB #19 bb_eksik ÇIKMADIK CANDAN UMUT KESİLMEZ · story Muğla (48) DALYAN · BB #20 bb_emoji BURSA (🧵🌰🔪)
- 2026-12-23 gun16 (Kırıkkale): sabah DALYAN · BB #21 bb_harf TELKARİ (KİRELTA) · story Aksaray (68) IHLARA · BB #22 bb_sehir ARTVİN (08)
- 2026-12-24 gun17 (Kayseri): sabah IHLARA · BB #23 bb_emoji ELİ AYAĞINA DOLAŞMAK (✋🦶🪢) · story Erzincan (24) KEMALİYE · BB #24 bb_eksik TATLI DİL YILANI DELİĞİNDEN ÇIKARIR
- 2026-12-25 gun18 (Amasya): sabah KEMALİYE · BB #25 bb_harf ÇATALHÖYÜK (HÜKATÖÇLYA) · story Mersin (33) TARSUS · BB #26 bb_emoji MANİSA (🍇🍬😢)
- 2026-12-26 gun19 (Niğde): sabah TARSUS · BB #27 bb_sehir HATAY (31) · story Elazığ (23) HARPUT · BB #28 bb_harf LÜLEBURGAZ (GALZÜBERUL)
- 2026-12-27 gun20 (Çankırı): sabah HARPUT · BB #29 bb_eksik DEVEYE HENDEK ATLATMAK · story Sakarya (54) SAPANCA · BB #30 bb_emoji ETEKLERİ ZİL ÇALMAK (👗🔔🥳)
→ 28 Aralık sabah story'si: SAPANCA (54). Sonraki BUL BAKALIM #31, "dun": {"no": 30, "answer": "ETEKLERİ ZİL ÇALMAK"}. Yılbaşı notu (31 Ara / 1 Oca) yukarıda.

## 2026-12-27 — Hafta planı 28 Aralık–3 Ocak (plan-2026-12-28.json, Telegram onayı bekliyor)
### Geçen hafta performansı (21–27 Ara; şifreli istatistik, olusturuldu 27.12 20:30)
- BUL BAKALIM ort. yorum/beğeni: bb_emoji 2.8/4.0 (#17, #20, #23, #26, #30) · bb_harf 2.0/5.0 (#18, #21, #25, #28) · bb_sehir 1.5/2.0 (#22, #27) · bb_eksik 1.3/3.0 (#19, #24, #29). Önceki haftaya göre yorumlar belirgin düştü (BB ortalaması ~5.4 → ~2.1). Kaydetme/paylaşım/izlenme hâlâ null.
- En iyi: #17 KULAK MİSAFİRİ (5 yorum, 6 beğeni), #28 LÜLEBURGAZ (4/5). En zayıf: #22 ARTVİN ve #24 TATLI DİL YILANI... (0 yorum, 2 beğeni); #20 BURSA 6 beğeni ama 0 yorum. (#29/#30 27.12'de, veri birkaç saatlik.)
- Sunucu/diğer (bilgi): "Senin ilin kaçıncı?" Reels 5 beğeni/2 yorum; Play yayın gönderisi (Buffer) 2 beğeni.
- Takipçi: 45 (20.12) → 49 (27.12), +4.
- Bilme oranı (28 gün): bb_eksik 13/13 %100 · bb_sehir 7/7 %100 · bb_harf 16/20 %80 · bb_emoji 17/26 %65 → hepsi "zorlaştır"; story sorusu 0/63 %0 → "kolaylaştır". En çok bilinen: #2 ISPARTA (8/7), #7 ÜZÜM ÜZÜME BAKA BAKA KARARIR (7/7); en az: #23 ELİ AYAĞINA DOLAŞMAK (1 deneyen, 0 bilen), #20 BURSA (0 deneyen); 28 günün en düşük oranlısı #6 GİRESUN (4/2).
### Bu hafta değişenler
- Format dağılımı (14 bölüm): bb_emoji 5, bb_harf 4, bb_sehir 3, bb_eksik 2 (eksik en zayıf → 3'ten 2'ye).
- Zorluk ayarı: bb_eksik açık harf ~%23 (5 harf; önce %27–30); bb_harf 8–10 harf, ipucu daha genel ("Bir oyun havası", "Anadolu efsanelerinden bir figür"); bb_emoji daha dolaylı (👀🛣️⏳, 👅🫗🗣️, 🌀🫓🌾); bb_sehir ipuçları "Bir il · N harf" ve dolaylı. Story sorusu bir kademe daha kolay: 1. ipucu cevabın türünü söylüyor ve çoğunda "______ Adası/Bahçeleri/Yaylası/Dağları" boşluklu kalıp; bilinen yerler. Not: story 28 günde 63 deneme, 0 bilen — kolaylaştırmaya rağmen hiç bilen yoksa sunucunun story cevabını yorumlarda tanıması kontrol edilmeli.
- Not: emoji bölümlerinde 3 satıra taşan uzun cevap (ör. 4 kelimelik atasözü) kutuları ipucu etiketine biniyor; emoji cevapları en fazla 2 satır (her satır ≤11 karakter) olmalı.
- Deney (bb_eksik, en zayıf): açıklamaya tek değişiklik olarak "Bu sözü en son kimden duydun? 👵 Cevabınla birlikte yaz!" sorusu (#35, #41). Gelecek hafta yorumlarını bb_eksik ortalaması 1.3 ile karşılaştır.
- Geçen haftanın bb_sehir deneyi ("arkadaşını etiketle"): #22 0, #27 3 yorum (ort. 1.5 < 3.3) → işe yaramadı, kaldırıldı.
- Hashtag: setler korundu (hashtag bazında veri yok).
- Oyun 27.12'de Google Play'de herkese açıldığı için sabah story'lerinde test oyuncusu şeridi kapatıldı ("test": false).
- Yılbaşı: #38 MİLLİ PİYANGO yılbaşı bölümü; 31 Ara/1 Oca "Yılbaşında oyunda 3x altın! 🎆", 2–3 Oca "Hafta sonu oyunda 2x altın!".
### Günler
- 2026-12-28 gun21 (oyun: Uşak): sabah SAPANCA (54) · BB #31 bb_harf OLTUTAŞI (ŞATIOLUT) · story Van (65) AKDAMAR · BB #32 bb_emoji GÖZÜ YOLDA KALMAK (👀🛣️⏳)
- 2026-12-29 gun22 (Hatay): sabah AKDAMAR · BB #33 bb_sehir SAMSUN (55) · story Hatay (31) KÜNEFE · BB #34 bb_emoji KAYSERİ (🥟⛷️🥩)
- 2026-12-30 gun23 (Yalova): sabah KÜNEFE · BB #35 bb_eksik ÇAM SAKIZI ÇOBAN ARMAĞANI · story Diyarbakır (21) HEVSEL · BB #36 bb_harf ŞAHMERAN (HANERŞAM)
- 2026-12-31 gun24 (Malatya): sabah HEVSEL · BB #37 bb_harf BEYPAZARI (ZAYRIBEPA) · story Rize (53) AYDER · BB #38 bb_emoji MİLLİ PİYANGO (🎫🍀💰)
- 2027-01-01 gun25 (Bilecik): sabah AYDER · BB #39 bb_sehir BAYBURT (69) · story Bartın (74) AMASRA · BB #40 bb_emoji DİL DÖKMEK (👅🫗🗣️)
- 2027-01-02 gun26 (Sinop): sabah AMASRA · BB #41 bb_eksik KEL ÖLÜR SIRMA SAÇLI OLUR · story Kırklareli (39) İĞNEADA · BB #42 bb_harf ÇİFTETELLİ (LETİÇEFTİL)
- 2027-01-03 gun27 (Erzincan): sabah İĞNEADA · BB #43 bb_sehir DÜZCE (81) · story Hakkari (30) CİLO · BB #44 bb_emoji KONYA (🌀🫓🌾)
→ 4 Ocak sabah story'si: CİLO (30). Sonraki BUL BAKALIM #45, "dun": {"no": 44, "answer": "KONYA"}.

## 2026-12-29 — KULLANICI KARARI: 19:30 Reels artık "81 İL YARIŞI" (haftalık hazırlık görevi için geçerli kural)
Kullanıcı ilk 81 İl Yarışı videosunu beğendi, 22:18'de Instagram'da yayınlattı ve "bu tür videoları izlenmeyen videoların yerine koy artık" dedi.
- Yeni günlük düzen: 09:00 story · 12:30 BUL BAKALIM (günde TEK bölüm) · 15:00 story · **19:30 81 İL YARIŞI** (üretim: tools/il_yarisi/BENIOKU.md). Haftalık görevin metnindeki "19:30 BUL BAKALIM" maddesinin yerine bu geçer.
- BUL BAKALIM numarası günde bir artar; "dun" bir önceki günün 12:30 bölümüdür. "Bugünkü story sorusunun cevabını da buraya yazabilirsin 🧠" satırı artık 12:30 açıklamasındadır.
- 30 Aralık–3 Ocak buna göre değişti: BB #35 ÇAM SAKIZI… (30 Ara), #36 BEYPAZARI (31 Ara), #37 BAYBURT (1 Oca), #38 KEL ÖLÜR… (2 Oca), #39 DÜZCE (3 Oca). 19:30'larda yarış 2, 3, 4, 5, 6.
- Yayınlanmayan, ileride kullanılabilecek sorular: ŞAHMERAN (bb_harf), DİL DÖKMEK (👅🫗🗣️), ÇİFTETELLİ (bb_harf), KONYA (🌀🫓🌾), MİLLİ PİYANGO (yılbaşına özel).
- Kazananlar: 1 Burdur (29 Ara) · 2 Adıyaman (30 Ara) · 3 Bartın (31 Ara) · 4 Uşak (1 Oca) · 5 Kayseri (2 Oca) · 6 Yalova (3 Oca).
→ 4 Ocak: sabah story'si CİLO (30). Sonraki BUL BAKALIM #40, "dun": {"no": 39, "answer": "DÜZCE"}. Sonraki yarış 7 ("Dünkü şampiyon Yalova").
- Performans raporunda 81 İL YARIŞI ile BUL BAKALIM'ın izlenme, paylaşım ve ortalama izleme süresini karşılaştır.

## 2026-12-30 — Bugün 12:30: "3 TUZAK SORU" (kullanıcı onayladı: "izlenmeyen video yerine paylaş")
- 12:30 BUL BAKALIM #35 yerine gun23/tuzak.mp4; 15:00 story sorusu yerine tuzak_story.jpg; 31 Aralık 09:00 story'si tuzak_cevap.jpg (10 bardak).
- #35 yayınlanmadı: 31 Aralık'taki #36 bu yüzden #34'ün (KAYSERİ) cevabını açıklar. Kullanılmayan: ÇAM SAKIZI ÇOBAN ARMAĞANI (bb_eksik), HEVSEL (story sorusu).

## 2026-12-30 (akşam) — KULLANICI KARARI: her gün gözlem testi + 81 il yarışı
"evet artık her gün bu tür videolar yükle". 31 Aralık'tan itibaren 12:30 = GÖZLEM TESTİ, 19:30 = 81 İL YARIŞI, 15:00 ve 09:00 story'leri gözlem testine bağlı.
- Bunları "Harfingo günlük video" görevi her akşam ertesi gün için üretir ve gunler dosyasına yazar (tools/il_yarisi/BENIOKU.md).
- HAFTALIK HAZIRLIK GÖREVİ İÇİN: haftayı eskisi gibi hazırla (4 paylaşımlık plan yedek olarak dursun, kullanıcı Telegram'dan onaylasın); 81 il yarışı ÜRETME, onu günlük görev yapar. Bu, 29 Aralık'taki "haftalık görev yarış üretsin" notunun yerine geçer. Performans raporunda gözlem testi ile yarışı da karşılaştır.
- Onaylanmayan haftada hiçbir şey yayınlanmaz; bu yüzden pazar onayı hâlâ şart.

## 2026-12-30 (18:15) — Paylaştırma çağrısı, iPhone videosu, TikTok/YouTube hazırlığı
- Kullanıcı "hepsini yapalım" dedi. 31 Aralık-3 Ocak'ın 8 videosunun sonuna "arkadaşına/hemşerine gönder" eklendi (cevap ve kazananlar aynı); kitte kalıcı.
- Neden: 20-29 Aralık "Bul Bakalım" videoları 162-1634 izlendi, hepsi toplam 2 kez paylaşıldı.
- iPhone duyuru videosu kitte (iphone.js). Uygulama App Store'da yayınlanmadan paylaşılmaz; o gün metin.json da değişir.
- TikTok ve YouTube: kullanıcı hesapları Buffer'a bağlayınca günlük görev aynı iki videoyu oraya da sıraya koyar (metinler instagram/gozlem/<gün>_diger.json).

## 2026-12-30 (21:45) — KULLANICI KARARI: 81 il yarışı yok
- Kullanıcı yarış Reels'ini istemedi ("sil istemiyorum artık onu"). Plandaki 31 Aralık-3 Ocak yarışları kaldırıldı, 19:30'a ikinci gözlem testi kondu. Yarış bir daha üretilmez, plana konmaz.

## 2026-12-31 — 19:30 tuzak sorular (kullanıcı izledi ve onayladı)
- 1 Ocak elma (2) · 2 Ocak yarış (2.) · 3 Ocak çocuk (AYŞE; 4 Ocak 12:30 açıklamasına gunluk.py ekler).
- Neden: 30 Aralık tuzak sorusu 12 saatte 2.371 izlenme, 15,5 sn ortalama izleme, 10 yorum, 3 paylaşım ile en iyi video oldu.

## 2026-12-31 (14:15) — TikTok ve YouTube açıldı
- TikTok @harfingo0 (Buffer kanalı 6b363476ff36e1dda2571b56), YouTube @harfingo (Buffer kanalı 6b3638baff36e1dda2577435). İkisine de ilk video olarak çay bardağı tuzak sorusu kondu, 31 Aralık 19:30 dolmuş testi sırada.
- TikTok: 1 Ocak'tan itibaren günlük görev Buffer ile koyar.
- YouTube: Buffer'ın ücretsiz planı YouTube'a otomatik yayına izin vermiyor; GÜNLÜK GÖREV YOUTUBE'U ATLAR, hata diye bildirmez. 31 Aralık 19:30-3 Ocak 19:30 videoları YouTube Stüdyo'da planlandı. Sonraki haftalar ana sohbette, kullanıcının bilgisayarı açıkken tools/il_yarisi/youtube_studio.js ile toplu planlanır.

## 2026-12-31 (17:00) — Tanıtım videosu
- instagram/tanitim/memleket_savasi.mp4: kullanıcı onayladı, Memleket Savaşı merkezde. 1 Ocak 17:00 Instagram ve TikTok (Buffer), YouTube (Stüdyo). Günlük plana dahil değil, günlük görev dokunmaz.

## 31 Aralık 2026 — Reklam izleyememe kaydı
- Oyuncu reklama basıp izleyemezse oyun sebebini `/v1/hata` (alan=reklam) ile bildirir; Telegram'a tek tek gitmez, 09:00 özetinde "🚫 Reklam izleyemeyen" satırı çıkar (`sunucu/tools/reklam_hata.py`, 30 gün saklanır).
- Yılbaşı Yarışı (31 Ara 23:00): ödül 2027/1000/500, bitirene 100. Davet ödülü 1 Oca gece yarısına kadar 2 kat (300/600; `odul.KAMPANYA`). Bildirim 19:45, story 20:00, 22:45 otomatik hatırlatma.

## 2027-01-01 (23:30) — Annen Gelmeden Bul, 1. bölüm (kullanıcı onayladı)
- 3 Ocak 12:30 dolmuş testi yerine "Annen gelmeden bul!" kondu: aynı dosya adı, yeni video, 15:00 ve 4 Ocak 09:00 story görselleri de değişti. Cevap: çorap kedinin kuyruğunda.
- Neden: dolmuş Instagram'da 24 saatte 173 izlenme, 0 yorum, 0 paylaşım aldı (YouTube'da 1.207 izlendi).
- Kaynak: tools/il_yarisi/kumanda.js (sahne), cekk.js (çekim; `node cekk.js <klasör> dosya.mp4 0 696`), ses_kumanda.py (ses). Story görselleri `kareler 3000`, cevap `kareler 2000`.
