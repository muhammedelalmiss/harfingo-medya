"""Yayın adaptörleri. Motor yalnızca bu arayüzü bilir: yayinla(paylasim) -> (ig_medya_id, link).

  GolgeYayinci     : hiçbir şey paylaşmaz; motorun kararını kaydetmek için kullanılır (geçiş dönemi).
  InstagramYayinci : medyayı herkese açık adrese koyar ve Graph API ile paylaşır.
Yeni bir kanal (Buffer, TikTok…) eklemek = bu arayüzde yeni bir sınıf.
"""
import os
import random
import shutil
from pathlib import Path
from datetime import datetime
from typing import Protocol

from .. import ayar

MEDYA = Path('/var/lib/harfingo-ig')   # Caddy /ig/* olarak sunar; Instagram dosyayı buradan çeker


def _kosul():
    """Katılım şartları modülü (tools/ig_kosul.py; eski otomasyonla tek kaynak)."""
    from ..etkilesim.cevaplayici import _kaliplar
    _kaliplar()  # tools yolunu ekler
    import ig_kosul
    return ig_kosul


class Yayinci(Protocol):
    mod: str

    def yayinla(self, p: dict) -> tuple[str | None, str | None]: ...


class GolgeYayinci:
    mod = 'golge'

    def yayinla(self, p):
        if not (ayar.REPO / p['medya_yolu']).is_file():
            raise FileNotFoundError(f'dosya yok: {p["medya_yolu"]}')
        return None, None


class InstagramYayinci:
    """Canlı yayın. Sabah cevap story'sine 'dünün ilk bilenleri' bandı, motorun veritabanından hesapladığı listeyle
    eski çizim koduyla (ig_oto.ilk_bilen_bandi) eklenir; çizilemezse story bantsız paylaşılır."""
    mod = 'canli'

    def __init__(self, istemci, medya_dizini=MEDYA, alan=ayar.ALAN):
        self.ig, self.dizin, self.alan = istemci, Path(medya_dizini), alan

    def _hazirla(self, yol):
        kaynak = (ayar.REPO / yol).resolve()
        if ayar.REPO.resolve() not in kaynak.parents or not kaynak.is_file():
            raise FileNotFoundError(f'dosya yok: {yol}')
        self.dizin.mkdir(parents=True, exist_ok=True)
        ad = f'{random.randrange(16 ** 12):012x}{kaynak.suffix.lower()}'
        hedef = self.dizin / ad
        shutil.copyfile(kaynak, hedef); os.chmod(hedef, 0o644)
        return f'https://{self.alan}/ig/{ad}', hedef

    def _bant(self, hedef, p):
        try:
            import json
            from ..etkilesim.cevaplayici import _kaliplar
            gun, anahtar = p['medya_yolu'].split('/')[0], p['medya_yolu'].split('/')[-1].split('.')[0]
            sonraki = (json.loads((ayar.REPO / gun / 'gun.json').read_text(encoding='utf-8')).get(anahtar) or {}).get(
                'next', 'Yeni soru bu akşam 21:00’de')
            _kaliplar().ilk_bilen_bandi(hedef, p['ilk_bilenler'], sonraki, p.get('bilen', 0))
        except Exception as e:
            print('ilk bilen bandı:', e, flush=True)   # bant çizilemezse story yine paylaşılır

    def yayinla(self, p):
        if p['tur'] != 'story' and p.get('aciklama'):
            K = _kosul()
            if K.kural_var(datetime.now(K.TR)):
                p = {**p, 'aciklama': K.kosul_ekle(p['aciklama'])}   # soru gönderilerine katılım şartları
        url, hedef = self._hazirla(p['medya_yolu'])
        if p.get('ilk_bilenler'):
            self._bant(hedef, p)
        if p['tur'] == 'story':
            alan = {'media_type': 'STORIES', ('video_url' if url.endswith('.mp4') else 'image_url'): url}
        elif p['tur'] == 'reel':
            alan = {'video_url': url, 'media_type': 'REELS', 'caption': p['aciklama'], 'share_to_feed': 'true'}
        else:
            alan = {'image_url': url, 'caption': p['aciklama']}
            if p['alt_metin']:
                alan['alt_text'] = p['alt_metin'][:1000]
        return self.ig.yayinla(alan)
