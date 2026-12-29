# 81 İl Yarışı (19:30 Reels serisi)

81 il plakalı toplarla gerçek fizik simülasyonunda yarışır; konuşma yok, müzik ve çarpma sesleri var, sonda 81 ilin sıralaması çıkar.
Kullanıcı 29.12.2026'da sohbette karar verdi: az izlenen videoların yerine bu tür videolar konacak. Bu yüzden her gün **19:30 Reels = 81 İl Yarışı**.

## Bir yarış üretmek (yaklaşık 10-15 dakika)
Kiti depo DIŞINDA bir klasöre kopyala (node_modules depoya girmesin), orada:

    cp -r tools/il_yarisi /tmp/yaris && cd /tmp/yaris && cp <oyun deposu>/harfingo/assets/logo.png . && npm i
    mkdir y7
    node fizik.mjs y7 7        # yarış no: parkur sırası, yönü ve sonuç bu numaradan çıkar
    python3 zaman.py y7
    # y7/ayar.json: {"no":7,"ust":"7. YARIŞ: 81 İL","alt":"Dünkü şampiyon X. Bugün kim?","palet":0..7}
    node cek.js y7 kareler 0.5 12 27.4 32   # y7/k_*.jpg karelerine bak
    bash uret.sh y7            # y7/reel.mp4 → gunN/reel.mp4

Gerekenler: google-chrome (WebGL yazılımla çalışır), node, ffmpeg, python3 numpy/scipy/soundfile.
Uzun komutları arka planda ama beklenerek çalıştır; birkaç yarışı sırayla üret.

## Kurallar
- Yarış numarası kesintisiz artar (gun*/gun.json içindeki en büyük "il_yarisi" no + 1).
- Kazanan elle seçilmez. fizik.mjs yalnızca çekişmeli (liderliği çok değişen, bitişi yakın) ilk yarışı alır.
- "alt" yazısında bir önceki yarışın kazananı söylenebilir; o günkü kazanan videodan önce (açıklamada da) yazılmaz.
- gun.json: "reel": {"kind":"il_yarisi","no":7}
- Açıklama: ilk satır "🏁 81 İL YARIŞI · N. YARIŞ"; ardından merak satırı, "Plakanı bul, şehrin kaçıncı olduysa yoruma yaz 👇 Hemşerine gönder, o da görsün!", oyun satırı (🎮 …) ve etiketler. Örnek: instagram/gunler/2026-12-30.txt
- Dosya 30 MB'yi geçmesin.
