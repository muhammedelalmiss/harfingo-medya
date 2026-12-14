"""Kelime bilinirlik puanı (Zipf ölçeği, 0–7): Türkçe metinlerde ne kadar sık geçtiği (wordfreq).

Ham sıklık iki yerde yanıltır; düzeltmeler:
  * Mastarlar (-MAK/-MEK) metinde nadiren mastar halinde geçer ("artmak" değil "artıyor", "arttı"): fiilin yaygın
    çekimlerinden en yükseği alınır.
  * Sözlük dışı (özel ad, il/ilçe) kelimeler bu ölçümde değerlendirilmez.
Kullanım: from bilinirlik import puan; puan('ARTMAK')
"""
from functools import lru_cache

from wordfreq import zipf_frequency

_ARKA, _ON = set('aıou'), set('eiöü')
_SERT = set('çfhkpsştç')


def kucuk(w):
    return w.replace('I', 'ı').replace('İ', 'i').lower()


def _ses(stem):
    v = next((ch for ch in reversed(stem) if ch in 'aıoueiöü'), 'a')
    dar = {'a': 'ı', 'ı': 'ı', 'o': 'u', 'u': 'u', 'e': 'i', 'i': 'i', 'ö': 'ü', 'ü': 'ü'}[v]
    genis = 'a' if v in _ARKA else 'e'
    return dar, genis


def fiil_bicimleri(w):
    s = kucuk(w)[:-3]
    if len(s) < 2:
        return []
    dar, genis = _ses(s)
    d = 't' if s[-1] in _SERT else 'd'
    unlu_son = s[-1] in 'aıoueiöü'
    out = [s + d + dar, s + d + dar + 'ğ' + dar, s + 'm' + genis, s + 'm' + genis + 'k',
           s + ('y' if unlu_son else '') + genis + 'n', s + 'm' + dar + 'ş']
    out.append((s[:-1] + dar if unlu_son else s + dar) + 'yor')
    out.append(s + ('y' if unlu_son else '') + genis + ('cak' if genis == 'a' else 'cek'))
    return out


@lru_cache(maxsize=None)
def puan(w):
    k = kucuk(w)
    z = zipf_frequency(k, 'tr')
    if len(k) > 4 and (k.endswith('mak') or k.endswith('mek')):
        z = max([z] + [zipf_frequency(b, 'tr') for b in fiil_bicimleri(w)])
    return z
