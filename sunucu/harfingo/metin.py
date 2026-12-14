"""Metin karşılaştırma yardımcıları (tek kaynak: eski tools/instagram.py ve ig_oto.py ile aynı kurallar)."""
import difflib
import re
import unicodedata

_TR = str.maketrans('ıışğüöç', 'iisguoc')


def sade(s):
    """Büyük/küçük harf, boşluk ve Türkçe karakter duyarsız biçim (kefalı = KEFALİ = kefali)."""
    s = (s or '').replace('İ', 'i').replace('I', 'ı').lower().translate(_TR)
    return ''.join(c for c in unicodedata.normalize('NFC', s) if c.isalnum())


def tahmin_mi(metin):
    """1-3 kelimelik, yalnızca harflerden oluşan yorum bir cevap denemesi sayılır."""
    m = re.sub(r'[^\w\s]', ' ', metin or '').split()
    return 0 < len(m) <= 3 and all(w.isalpha() for w in m)


def yakin_mi(metin_sade, hedef_sade, esik=0.75):
    return bool(hedef_sade) and difflib.SequenceMatcher(None, metin_sade, hedef_sade).ratio() >= esik


def soru_anahtari(caption):
    """Açıklamanın ilk satırından ('gunun_sorusu', N) ya da ('bul_bakalim', N)."""
    m = re.search(r'GÜNÜN SORUSU · (\d+)', caption or '')
    if m:
        return 'gunun_sorusu', int(m.group(1))
    m = re.search(r'BUL BAKALIM #(\d+)', caption or '')
    return ('bul_bakalim', int(m.group(1))) if m else None
