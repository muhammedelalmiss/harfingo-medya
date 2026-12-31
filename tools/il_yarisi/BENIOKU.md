# Günlük videolar: iki gözlem testi (12:30 ve 19:30)

Kullanıcı 30.12.2026'da "artık her gün bu tür videolar yükle" dedi, aynı akşam 81 il yarışını istemediğini söyledi. **81 il yarışı artık üretilmez ve paylaşılmaz** (yaris.js, fizik.mjs, uret.sh yalnızca arşiv).
Her gün: 09:00 story dünkü 12:30 testinin cevabı · 12:30 Reels gözlem testi (altında dün akşamki testin cevabı) · 15:00 story aynı sorunun çağrısı · 19:30 Reels ikinci gözlem testi (öğlenkinin öteki türü).
Bunları her akşam "Harfingo günlük video" görevi ertesi gün için üretir ve instagram/gunler/<tarih>.txt içine yazar.

## Kurulum ve çalıştırma
    pip install --break-system-packages numpy scipy soundfile   # yoksa
    cp -r tools/il_yarisi /tmp/kit && cd /tmp/kit && cp <oyun deposu>/harfingo/assets/logo.png . && npm i
    python3 gunluk.py <harfingo-medya yolu> <YYYY-AA-GG>        # 15-25 dakika; uzun sürer, beklenerek/arka planda çalıştır
Sonra instagram/gozlem/ içindeki mp4'ten kareler çıkarıp bak, commit + push et. Kit klasörünü (node_modules, g*/ y*/) depoya koyma.

## Parçalar
- goz_a.js: yüzük–fincan / altın harf–tas (ayar: tohum, tema "yuzuk"|"harf", harf, turlar [adet, süre, aynı anda kaç çift, dönme]).
- goz_b.js: dolmuş sayma (ayar: ilk, plan ["++-+", …], adim). Kare 2000 = cevap ekranı, 3000 = story ekranı.
- tuzak.js + cekt.js: "3 tuzak soru" (tek bölüm, sorular kodda). fizik.mjs/yaris.js/uret.sh: eski 81 il yarışı, KULLANILMAZ.
- instagram/gozlem/durum.json: yapılmış bölümler, cevaplar, yarış kazananları. Elle silme.

- metin.json: videolardaki ve açıklamalardaki mağaza cümlesi. iPhone App Store'da yayınlanınca "magaza": "App Store ve Google Play’de ücretsiz", "aciklama": "App Store ve Google Play'de ücretsiz" yapılır.
- instagram/gozlem/<gün>_diger.json: aynı iki videonun TikTok ve YouTube Shorts metni (saat, video, başlık, metin).
- iphone.js + ceki.js + goz/ses_iphone.py: iPhone duyuru videosu. Apple onaylayıp kullanıcı uygulamayı yayınlamadan PAYLAŞILMAZ.

- Tuzak sorular (tuzak2.js, bash tuzak/uret.sh <klasör>, örnek ayarlar tuzak/ornek): 3 sorulu video. durum.json "tuzak" listesinde bir güne kayıt varsa gunluk.py o günün 19:30'una dokunmaz, cevabı ertesi gün 12:30 açıklamasına ekler. Aynı sorular tekrar kullanılmaz; yeni soru yeni sahne ister, ana sohbette yapılır ve kullanıcıya gösterilir.

## Kurallar
- YouTube'a Buffer ile paylaşım denenmez (ücretsiz planda kapalı). YouTube, youtube_studio.js ile elle planlanır; günlük görev atlar.
- Her videonun sonunda "arkadaşına/hemşerine gönder" çağrısı kalır (en zayıf sayımız paylaşımdı).
- Cevap videoda ve açıklamada yazılmaz; 12:30'unki ertesi sabah 09:00 story'sinde, 19:30'unki ertesi gün 12:30 açıklamasında verilir.
- Kazanan ya da cevap elle seçilmez.
- Konuşma/seslendirme yok (kullanıcı yapay sesi beğenmedi). Kopya yok: başka hesapların videoları aynen yapılmaz.
