"""Harfingo Instagram komutları.

  python -m harfingo goc          şema göçlerini uygula
  python -m harfingo ice-aktar    git'teki içerik paketini veritabanına aktar
  python -m harfingo tur          bir tur: içe aktar → topla → değerlendir → yayın motoru
  python -m harfingo rapor [GÜN]  gölge karşılaştırma raporu (Telegram'a); GÜN yoksa bugün
  python -m harfingo durum        sayılar ve son kararlar
  python -m harfingo oyun-aktar [--zorla]   oyun içeriğini (levels.json + gece üretilenler) veritabanına aktar
  python -m harfingo oyun-karsilastir       veritabanından üretilen levels.json yayındakiyle aynı mı?
  python -m harfingo kelime KELİME          kelimenin sözlük durumu ve kullanıldığı iller

Yayın modu HARFINGO_IG_MOD ortam değişkeninden: 'golge' (varsayılan, hiçbir şey paylaşmaz) ya da 'canli'.
"""
import argparse
import json
import os
import sys
import traceback
from datetime import date, datetime

from . import ayar, db


def _yayinci(ig):
    from .yayin import adaptor
    if os.environ.get('HARFINGO_IG_MOD', 'golge') == 'canli':
        return adaptor.InstagramYayinci(ig)
    return adaptor.GolgeYayinci()


def ice_aktar():
    from .icerik import ice_aktar as ia
    with db.islem() as c:
        oz = ia.depodan(c)
    return oz


def tur(args):
    from .dis import instagram, telegram
    from .etkilesim import degerlendir, toplayici
    from .yayin import motor
    oz = {}
    try:   # içe aktarma bozulsa da (ör. hatalı paket) toplama ve değerlendirme sürer; yayın son geçerli planla çalışır
        oz['ice_aktar'] = ice_aktar()
    except Exception as e:
        oz['ice_aktar_hata'] = str(e)[:300]
        if not args.sessiz:
            telegram.gonder(f'⚠️ Instagram içerik paketi veritabanına aktarılamadı: {str(e)[:300]}')
    try:   # oyun içeriği: kaynak değişmediyse iş yapmaz
        from .oyun import ice_aktar as oyun_ia
        with db.islem() as c:
            oz['oyun'] = oyun_ia.aktar(c)
    except Exception as e:
        oz['oyun_hata'] = str(e)[:300]
    try:   # oyuncu/büyüme SQLite aynası: dosyalar değişmediyse iş yapmaz
        from .oyuncu import ayna
        with db.islem() as c:
            oz['ayna'] = ayna.yansit(c)
    except Exception as e:
        oz['ayna_hata'] = str(e)[:300]
    ig = instagram.Instagram()
    with db.baglan() as c:
        oz['yayin'] = [(str(p['tarih']), f'{p["saat"]:%H:%M}', p['tur'], d) for p, d in
                       motor.tur(c, _yayinci(ig), bildir=telegram.gonder if not args.sessiz else print)]
        if ig.hazir and not args.toplama_yok:
            try:
                oz['topla'] = toplayici.topla(c, ig)
            except Exception as e:
                c.rollback(); oz['topla_hata'] = str(e)[:300]
        oz['degerlendir'] = degerlendir.degerlendir(c)
    print(json.dumps(oz, ensure_ascii=False, default=str))
    return oz


def rapor(args):
    from .dis import telegram
    from .golge import karsilastir
    gun = date.fromisoformat(args.gun) if args.gun else datetime.now(ayar.TR).date()
    with db.baglan() as c:
        metin, _ = karsilastir.rapor(c, gun)
    print(metin)
    if not args.yazdir:
        telegram.gonder(metin)


def oyun_komutu(a):
    from .oyun import disa_aktar, ice_aktar as oyun_ia, sorgular
    if a.komut == 'oyun-aktar':
        with db.islem() as c:
            print(json.dumps(oyun_ia.aktar(c, zorla=a.zorla), ensure_ascii=False))
    elif a.komut == 'oyun-karsilastir':
        with db.baglan() as c:
            ok, aciklama = disa_aktar.karsilastir(c)
        print(('✅ ' if ok else '⚠️ ') + aciklama)
        return 0 if ok else 2
    elif a.komut == 'kelime':
        with db.baglan() as c:
            print(json.dumps(sorgular.kelime(c, a.kelime), ensure_ascii=False, default=str))
    return 0


def durum(_):
    with db.baglan() as c:
        for ad in ('oyun.kelime', 'oyun.bulmaca', 'oyun.bulmaca_kelime', 'oyuncu.durum', 'oyuncu.durum_gunluk', 'oyuncu.kayit',
                   'oyuncu.satin_alma', 'oyuncu.odul_kod', 'oyuncu.davet', 'buyume.huni'):
            print(f'{ad:20} {c.execute(f"SELECT count(*) AS n FROM {ad}").fetchone()["n"]}')
        for ad in ('bulmaca', 'paylasim', 'onay', 'yayin_denemesi', 'medya', 'kullanici', 'yorum', 'deneme', 'medya_metrik', 'hesap_metrik'):
            print(f'{ad:16} {c.execute(f"SELECT count(*) AS n FROM ig.{ad}").fetchone()["n"]}')
        for r in c.execute('SELECT p.tarih, p.saat, p.tur, d.mod, d.durum, d.neden, d.hata FROM ig.yayin_denemesi d '
                           'JOIN ig.paylasim p ON p.id=d.paylasim_id ORDER BY d.an DESC LIMIT 10'):
            print(r)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='harfingo')
    alt = ap.add_subparsers(dest='komut', required=True)
    alt.add_parser('goc')
    alt.add_parser('ice-aktar')
    t = alt.add_parser('tur'); t.add_argument('--sessiz', action='store_true'); t.add_argument('--toplama-yok', action='store_true')
    r = alt.add_parser('rapor'); r.add_argument('gun', nargs='?'); r.add_argument('--yazdir', action='store_true')
    alt.add_parser('durum')
    o = alt.add_parser('oyun-aktar'); o.add_argument('--zorla', action='store_true')
    alt.add_parser('oyun-karsilastir')
    k = alt.add_parser('kelime'); k.add_argument('kelime')
    a = ap.parse_args(argv)
    try:
        if a.komut == 'goc':
            db.goc()
        elif a.komut == 'ice-aktar':
            print(json.dumps(ice_aktar(), ensure_ascii=False, default=str))
        elif a.komut == 'tur':
            tur(a)
        elif a.komut == 'rapor':
            rapor(a)
        elif a.komut == 'durum':
            durum(a)
        elif a.komut in ('oyun-aktar', 'oyun-karsilastir', 'kelime'):
            return oyun_komutu(a)
    except Exception:
        traceback.print_exc()
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
