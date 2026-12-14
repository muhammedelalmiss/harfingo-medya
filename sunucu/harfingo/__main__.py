"""Harfingo Instagram komutları.

  python -m harfingo goc          şema göçlerini uygula
  python -m harfingo ice-aktar    git'teki içerik paketini veritabanına aktar
  python -m harfingo tur          bir tur: içe aktar → topla → değerlendir → yayın motoru
  python -m harfingo rapor [GÜN]  gölge karşılaştırma raporu (Telegram'a); GÜN yoksa bugün
  python -m harfingo durum        sayılar ve son kararlar
  python -m harfingo oyun-aktar [--zorla]   oyun içeriğini (levels.json + gece üretilenler) veritabanına aktar
  python -m harfingo oyun-karsilastir       veritabanından üretilen levels.json yayındakiyle aynı mı?
  python -m harfingo kelime KELİME          kelimenin sözlük durumu ve kullanıldığı iller
  python -m harfingo oyuncu-rapor [--yazdir]  haftalık oyuncu tutma raporu (Telegram'a)
  python -m harfingo veri-disa              haftalık görev için özet JSON (şifrelenip sunucu-veri dalına gider)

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
        # yorum cevapları ve şampiyonlar: HARFINGO_IG_CEVAP=canli olmadıkça yalnızca karar kaydedilir (gölge)
        from .etkilesim import cevaplayici, sampiyon
        cmod = 'canli' if os.environ.get('HARFINGO_IG_CEVAP') == 'canli' and ig.hazir else 'golge'
        try:
            oz['cevap'] = cevaplayici.uygula(c, ig, cmod)
        except Exception as e:
            c.rollback(); oz['cevap_hata'] = str(e)[:300]
        try:
            oz['sampiyon'] = sampiyon.tur(c, ig, cmod, bildir=telegram.gonder)
        except Exception as e:
            c.rollback(); oz['sampiyon_hata'] = str(e)[:300]
    print(json.dumps(oz, ensure_ascii=False, default=str))
    return oz


def rapor(args):
    from .dis import telegram
    from .golge import karsilastir
    gun = date.fromisoformat(args.gun) if args.gun else datetime.now(ayar.TR).date()
    with db.baglan() as c:
        # saklama süresi: bölüm olayları en fazla 12 ay (gizlilik politikası)
        c.execute("DELETE FROM oyun.bolum_olay WHERE an < now() - interval '365 days'"); c.commit()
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


def veri_disa():
    """Haftalık içerik görevi için özet. Şifrelenip (sunucu/veri-acik-anahtar.pem) depoya gider; yine de kullanıcı adı ve
    bulmaca CEVABI içermez, yalnızca sayılar."""
    import decimal
    from .etkilesim import sorgular
    with db.baglan() as c:
        v = {
            'olusturuldu': datetime.now(ayar.TR).isoformat(timespec='seconds'),
            'zorluk_hedefi': {'alt': sorgular.HEDEF_ALT, 'ust': sorgular.HEDEF_UST, 'en_az_deneyen': sorgular.EN_AZ_DENEYEN},
            'zorluk': sorgular.zorluk_onerisi(c),
            'bulmacalar': [{k: r[k] for k in ('gun', 'seri', 'format', 'no', 'deneyen', 'bilen')} for r in sorgular.bulmaca_oranlari(c)],
            'format_performansi': sorgular.format_performansi(c),
            'gonderiler': c.execute(
                "SELECT caption_ilk AS baslik, tur, yayin_an, begeni, yorum, erisim, izlenme, kaydetme, paylasim, toplam_etkilesim "
                "FROM ig.medya_son_metrik WHERE yayin_an > now() - interval '28 days' ORDER BY yayin_an").fetchall(),
            'takipci_gunluk': c.execute(
                "SELECT DISTINCT ON (gun) gun, takipci FROM (SELECT (an AT TIME ZONE 'Europe/Istanbul')::date AS gun, an, takipci "
                "FROM ig.hesap_metrik WHERE an > now() - interval '35 days') x ORDER BY gun, an DESC").fetchall(),
            'oyuncu_gunluk': c.execute("SELECT gun, oynayan, ilk_gun, ort_seviye FROM oyuncu.gunluk_ozet "
                                       "WHERE gun > now() - interval '35 days' ORDER BY gun").fetchall(),
        }
    return json.dumps(v, ensure_ascii=False, indent=1,
                      default=lambda o: float(o) if isinstance(o, decimal.Decimal) else str(o))


def oyuncu_rapor(a):
    from .dis import telegram
    from .oyuncu import analiz
    with db.baglan() as c:
        metin = analiz.rapor(c, datetime.now(ayar.TR).date())
    print(metin)
    if not a.yazdir:
        telegram.gonder(metin)


def panel(a):
    """Telegram paneli için kısa metinler (harfingo-bot çağırır)."""
    from .etkilesim import sorgular
    from .oyun import olay, sorgular as osorg
    with db.baglan() as c:
        if a.ne == 'zorluk':
            s = ['🎚 Instagram zorluğu (son 28 gün; hedef: denediklerin %10–40\'ı bilsin)']
            for x in sorgular.zorluk_onerisi(c):
                oran = f'%{round(100 * x["bilme_orani"])}' if x['bilme_orani'] is not None else '—'
                s.append(f'• {x["grup"]}: {x["bilen"]}/{x["deneyen"]} bildi ({oran}) → {x["oneri"]}')
            if len(s) == 1:
                s.append('Henüz veri yok (yorumlar toplanınca dolar).')
            zor = olay.zor_bolumler(c)
            s.append('\n🧗 Oyunda en zor bölümler (28 gün, ≥5 başlayan)')
            s += [f'• {z["bolum"] or "Günün Şehri " + (z["il_ad"] or "")}: {z["bitiren"]}/{z["baslayan"]} bitirdi'
                  + (f', medyan {round(z["medyan_sure_sn"] / 60, 1)} dk' if z['medyan_sure_sn'] else '')
                  + (f', {z["ort_ipucu"]} ipucu' if z['ort_ipucu'] is not None else '') for z in zor] or \
                 ['Henüz veri yok (oyunun bölüm olayları sürümü yayınlanınca dolar).']
            print('\n'.join(s))
        elif a.ne == 'kelime':
            k = osorg.kelime(c, a.arg or '')
            if not k:
                print(f'"{(a.arg or "").upper()}" veritabanında yok (hiçbir bulmacada ve sözlükte geçmiyor).'); return
            print(f'🔤 {k["kelime"]} ({k["uzunluk"]} harf) · sözlükte: {"evet" if k["sozlukte"] else "hayır"}\n'
                  f'Izgarada {k["izgarada"]} kez, bonus listesinde {k["bonusta"]} kez · {k["il_sayisi"]} ilde'
                  + (': ' + ', '.join(r['ad'] for r in c.execute('SELECT ad FROM oyun.il WHERE plaka = ANY(%s) ORDER BY plaka',
                                                                  ((k['iller'] or [])[:20],))) if k['il_sayisi'] else ''))
            ayni = osorg.harf_seti_kullanildi_mi(c, k['kelime'])
            if ayni:
                print(f'Aynı harf setiyle bulmaca: {", ".join(r["kimlik"] for r in ayni[:5])}')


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
    alt.add_parser('veri-disa')
    pn = alt.add_parser('panel'); pn.add_argument('ne', choices=['zorluk', 'kelime']); pn.add_argument('arg', nargs='?')
    orp = alt.add_parser('oyuncu-rapor'); orp.add_argument('--yazdir', action='store_true')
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
        elif a.komut == 'oyuncu-rapor':
            oyuncu_rapor(a)
        elif a.komut == 'panel':
            panel(a)
        elif a.komut == 'veri-disa':
            print(veri_disa())
        elif a.komut in ('oyun-aktar', 'oyun-karsilastir', 'kelime'):
            return oyun_komutu(a)
    except Exception:
        traceback.print_exc()
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
