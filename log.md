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
