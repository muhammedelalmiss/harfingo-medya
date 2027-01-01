"""Instagram soru etkinliklerinin katılım şartları (15.12.2026'dan itibaren paylaşılan sorular için).

Şartlar (açıklamaya otomatik eklenir): takip et, beğen, cevabı yorumla ve bir arkadaşını etiketle, gönderiyi bir
arkadaşına gönder. Instagram'ın arayüzü takip, beğeni ve DM paylaşımını göstermediği için otomatik kontrol edilen tek
şart yorumdur: doğru cevap + aynı gönderide (aynı ya da başka yorumda) bir arkadaş etiketi (@kullanıcı; @harfingo ve
kişinin kendisi sayılmaz). Etiketsiz doğru cevap geçersizdir: ilk bilen, story ve şampiyonluk sayımına girmez.
Geçerlilik anı = doğru cevap ile etiketin geç olanı. Takip ve beğeni, ödül alacak kişiler için elle kontrol edilir.

Hem eski otomasyon (tools/ig_oto.py, harfingo-igyayin) hem yeni sistem (sunucu/harfingo) bu dosyayı kullanır.
"""
import re
from datetime import datetime, timedelta, timezone

TR = timezone(timedelta(hours=3))
BASLANGIC = datetime(2026, 12, 15, tzinfo=TR)
_ETIKET = re.compile(r'@([A-Za-z0-9._]{1,30})')

KATILIM = ('📌 Katılım şartları:\n'
           '1️⃣ @harfingo\'yu takip et\n'
           '2️⃣ Gönderiyi beğen ❤️\n'
           '3️⃣ Cevabını yorumla ve bir arkadaşını etiketle 👥\n'
           '4️⃣ Gönderiyi bir arkadaşına gönder 📤\n'
           'Etiketsiz (sadece cevap yazılan) yorumlar geçersiz sayılır. Şartları sağlayan ilk bilenler story\'de 🥇, '
           'haftanın şampiyonları oyunda altın ödülü kazanır 🎁\n'
           'Bu etkinlik Instagram tarafından desteklenmemekte, yönetilmemekte ve onaylanmamaktadır.')


# İndirme çağrısı: soru gönderilerine (katılım şartlarından önce) eklenir; takipçiyi oyuncuya çevirmek için.
INDIR = ('📲 Harfingo ücretsiz! Profildeki linkten indir, kelimeleri oyunda da bul. '
         'Her akşam 21:00 yarış, Memleket Savaşı ve 81 il seni bekliyor 🇹🇷')


def kural_var(yayin_an):
    """Bu gönderide katılım şartı geçerli mi (15.12.2026 TR ve sonrası)."""
    if yayin_an is None:
        return False
    if isinstance(yayin_an, str):
        yayin_an = datetime.fromisoformat(yayin_an.replace('+0000', '+00:00'))
    return yayin_an >= BASLANGIC


def etiketli(metin, kendi=''):
    """Yorumda bir arkadaş etiketi var mı (@harfingo ve kişinin kendisi hariç)."""
    kendi = (kendi or '').lower().lstrip('@')
    return any(m.lower() not in ('harfingo', kendi) for m in _ETIKET.findall(metin or ''))


def soru_mu(caption):
    return bool(re.search(r'GÜNÜN SORUSU|BUL BAKALIM|SIFIRINCI HAT', caption or ''))


def kosul_ekle(caption):
    """Soru gönderisinin açıklamasına katılım şartlarını ekler (hashtag satırından önce). Zaten varsa ya da soru değilse
    olduğu gibi döner."""
    if not caption or not soru_mu(caption) or 'Katılım şartları' in caption:
        return caption
    indir = '' if 'linkten indir' in caption else INDIR + '\n\n'
    satirlar = caption.rstrip('\n').split('\n')
    i = len(satirlar)
    while i > 0 and (satirlar[i - 1].strip().startswith('#') or not satirlar[i - 1].strip()):
        i -= 1
    govde, etiket = '\n'.join(satirlar[:i]).rstrip(), '\n'.join(s for s in satirlar[i:] if s.strip())
    return govde + '\n\n' + indir + KATILIM + ('\n\n' + etiket if etiket else '')


def gecerli_zamanlar(yorumlar, hedef_mi, kural, ben='harfingo'):
    """{kullanıcı: geçerli doğru cevap zamanı}. yorumlar: [{'username','text','timestamp'}] (sıra önemsiz);
    hedef_mi(metin) → doğru mu. Kural yoksa ilk doğru cevabın zamanı; varsa doğru cevap ile ilk etiketin geç olanı."""
    dogru, etiket = {}, {}
    for y in sorted(yorumlar, key=lambda y: y.get('timestamp', '')):
        u = (y.get('username') or '').lower(); ts = y.get('timestamp', ''); t = y.get('text') or ''
        if not u or u == ben:
            continue
        if hedef_mi(t):
            dogru.setdefault(u, ts)
        if etiketli(t, u):
            etiket.setdefault(u, ts)
    if not kural:
        return dogru
    return {u: max(ts, etiket[u]) for u, ts in dogru.items() if u in etiket}
