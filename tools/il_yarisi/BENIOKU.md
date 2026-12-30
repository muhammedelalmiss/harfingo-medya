# Günlük videolar: gözlem testi (12:30) ve 81 il yarışı (19:30)

Kullanıcı 30.12.2026'da "artık her gün bu tür videolar yükle" dedi. Her gün:
- 09:00 story: dünkü gözlem testinin cevabı · 12:30 Reels: gözlem testi · 15:00 story: aynı sorunun çağrısı · 19:30 Reels: 81 il yarışı.
Bunları her akşam "Harfingo günlük video" görevi ertesi gün için üretir ve instagram/gunler/<tarih>.txt içine yazar.

## Kurulum ve çalıştırma
    pip install --break-system-packages numpy scipy soundfile   # yoksa
    cp -r tools/il_yarisi /tmp/kit && cd /tmp/kit && cp <oyun deposu>/harfingo/assets/logo.png . && npm i
    python3 gunluk.py <harfingo-medya yolu> <YYYY-AA-GG>        # 15-25 dakika; uzun sürer, beklenerek/arka planda çalıştır
Sonra instagram/gozlem/ içindeki mp4'ten kareler çıkarıp bak, commit + push et. Kit klasörünü (node_modules, g*/ y*/) depoya koyma.

## Parçalar
- goz_a.js: yüzük–fincan / altın harf–tas (ayar: tohum, tema "yuzuk"|"harf", harf, turlar [adet, süre, aynı anda kaç çift, dönme]).
- goz_b.js: dolmuş sayma (ayar: ilk, plan ["++-+", …], adim). Kare 2000 = cevap ekranı, 3000 = story ekranı.
- tuzak.js + cekt.js: "3 tuzak soru" (tek bölüm, sorular kodda). fizik.mjs/yaris.js/uret.sh: 81 il yarışı.
- instagram/gozlem/durum.json: yapılmış bölümler, cevaplar, yarış kazananları. Elle silme.

- metin.json: videolardaki ve açıklamalardaki mağaza cümlesi. iPhone App Store'da yayınlanınca "magaza": "App Store ve Google Play’de ücretsiz", "aciklama": "App Store ve Google Play'de ücretsiz" yapılır.
- instagram/gozlem/<gün>_diger.json: aynı iki videonun TikTok ve YouTube Shorts metni (saat, video, başlık, metin).
- iphone.js + ceki.js + goz/ses_iphone.py: iPhone duyuru videosu. Apple onaylayıp kullanıcı uygulamayı yayınlamadan PAYLAŞILMAZ.

## Kurallar
- Her videonun sonunda "arkadaşına/hemşerine gönder" çağrısı kalır (en zayıf sayımız paylaşımdı).
- Cevap videoda ve açıklamada yazılmaz; ertesi sabah 09:00 story'sinde açıklanır. Yarışın kazananı da önceden yazılmaz.
- Kazanan ya da cevap elle seçilmez.
- Konuşma/seslendirme yok (kullanıcı yapay sesi beğenmedi). Kopya yok: başka hesapların videoları aynen yapılmaz.
