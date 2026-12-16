"""Kullanıcı adlarında argo, küfür, hakaret ve yetkili taklidini engeller.
Uygulamadaki eşi: Harfingo-Flutter harfingo/lib/logic/isim_filtre.dart — listeler birlikte güncellenmeli.
Sadeleştirme: Türkçe harfler katlanır, rakam/simge benzerleri harfe çevrilir, tekrar eden harfler teke iner.
"""
import re

ICINDE = ['orospu', 'orosbu', 'oruspu', 'orspu', 'amcik', 'amck', 'aminako', 'aminak', 'aminasok', 'aminisok', 'aminiko', 'amindako', 'anaskm', 'anasini', 'avradini', 'bacini', 'sikerim', 'sikeyim', 'siktir', 'siktim', 'sikis', 'sikik', 'sikim', 'yarrak', 'yarak', 'dalyarak', 'pezevenk', 'pezeveng', 'kahpe', 'kaltak', 'surtuk', 'fahise', 'kerhane', 'gotveren', 'gotlek', 'gotune', 'gotunu', 'tassak', 'tasak', 'yavsak', 'kevase', 'sktr', 'sktir', 'skrm', 'skym', 'skiym', 'gavat', 'serefsiz', 'haysiyetsiz', 'pickurusu', 'ananiz', 'ananin', 'anani', 'babani', 'porno', 'seks', 'sex', 'fuck', 'fck', 'shit', 'bitch', 'pussy', 'whore', 'slut', 'asshole', 'dick', 'cock', 'penis', 'vajina', 'vagina', 'gerizekali', 'dangalak', 'hitler', 'admin', 'moderator', 'yonetici', 'yetkili', 'harfingo', 'pusulagames', 'destekekibi']
BASINDA = ['sik', 'amk', 'amq', 'ibne', 'ipne', 'pic', 'got', 'salak', 'aptal', 'ahmak', 'pust']
TAM = ['amk', 'amq', 'aq', 'mk', 'amc', 'oc', 'mal', 'pic', 'got', 'sik', 'am', 'meme', 'nigger', 'nigga', 'nazi', 'isid', 'pkk', 'sg']
BEYAZ = ['sikke', 'gotik', 'gotham', 'picasso', 'pickle', 'ocak', 'ocal', 'malik', 'malatya', 'skor', 'skate', 'sky', 'skyler', 'ski', 'skip', 'mali', 'mala', 'malkoc', 'malazgirt']

_KATLA = {'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u',
          '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '8': 'b', '9': 'g', '@': 'a', '$': 's', '!': 'i', '|': 'i'}


def sadele(ad):
    ad = (ad or '').replace('I', 'ı').replace('İ', 'i').lower()
    s = ''.join(k if 'a' <= k <= 'z' and len(k) == 1 else ' ' for k in (_KATLA.get(ch, ch) for ch in ad))
    s = re.sub(r'([a-z])\1+', r'\1', s)
    return re.sub(r' +', ' ', s).strip()


_ICINDE = [sadele(k) for k in ICINDE]
_BASINDA = [sadele(k) for k in BASINDA]
_TAM = {sadele(k) for k in TAM}
_BEYAZ = [sadele(k) for k in BEYAZ]


def uygunsuz(ad):
    s = sadele(ad)
    if not s:
        return False
    bitisik = s.replace(' ', '')
    if any(k in bitisik for k in _ICINDE):
        return True
    for w in s.split(' ') + [bitisik]:
        if w in _TAM:
            return True
        if any(w.startswith(b) for b in _BEYAZ):
            continue
        if any(w.startswith(b) for b in _BASINDA):
            return True
    return False


def temiz_ad(ad, yedek='Oyuncu'):
    """Herkese gösterilecek ad: uygunsuzsa yedek ad."""
    return yedek if uygunsuz(ad) else ad
