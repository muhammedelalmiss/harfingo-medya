"""Gölge dönemi karşılaştırması: yeni yapının kararları eski (dosya tabanlı) sistemle tutuyor mu?

  * Yayın: her paylaşım için gölge motorun kararı (golge/iptal/yok) ↔ eski paylaşımcının sonucu (ig_yayin.json).
  * Etkileşim: story sorusunun ilk bileni (eski: ig_oto.json st_ilk) ↔ veritabanındaki ilk doğru.
Rapor her gece Telegram'a gider; uyuşmazlık yoksa geçiş için güven kazanılır.
"""
import json
from datetime import timedelta

from .. import ayar
from ..etkilesim import sorgular


def _json(p):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def yayin(c, gun, eski=None):
    eski = _json(ayar.ESKI_YAYIN_DURUM) if eski is None else eski
    satir, uyusmaz = [], []
    for p in c.execute("SELECT p.*, o.kaynak AS onay_kaynak, "
                       "(SELECT durum FROM ig.yayin_denemesi d WHERE d.paylasim_id=p.id AND d.mod='golge' ORDER BY an DESC, id DESC LIMIT 1) AS yeni "
                       "FROM ig.paylasim p LEFT JOIN ig.onay o ON o.tarih=p.tarih WHERE p.tarih=%s AND NOT p.iptal ORDER BY p.saat",
                       (gun,)).fetchall():
        e = (eski.get(f'{gun.isoformat()}|{p["saat"]:%H:%M}|{p["medya_yolu"]}') or {}).get('durum')
        y = p['yeni']
        if p['onay_kaynak'] == 'buffer':
            ok = y in (None, 'iptal') and e is None
        else:
            ok = (y == 'golge') == (e == 'yayinda')
        satir.append((p['saat'], p['tur'], e or '-', y or '-', ok))
        if not ok:
            uyusmaz.append(f'{p["saat"]:%H:%M} {p["tur"]} {p["medya_yolu"]}: eski={e or "-"} yeni={y or "-"}')
    return satir, uyusmaz


def story_ilk(c, gun, eski=None):
    eski = _json(ayar.ESKI_OTO_DURUM) if eski is None else eski
    e = (eski.get('st_ilk') or {}).get(gun.isoformat())
    y = next((u for etiket, u in sorgular.ilk_bilenler(c, gun, 10) if etiket == 'Story sorusu'), None)
    return e, y


def cevaplar(c, gun, eski=None, simdi=None):
    """O gün (TR) yazılan yorumlar: yeni sistemin cevap kararı ↔ eski sistemin işlediği yorumlar (ig_oto.json 'cevaplanan').
    Son 30 dakikanın yorumları sayılmaz (eski sistem 10 dakikada bir çalışır)."""
    eski = _json(ayar.ESKI_OTO_DURUM) if eski is None else eski
    eski_islenen = set(eski.get('cevaplanan', []))
    yeni = c.execute("""
      SELECT y.ig_id, k.kullanici_adi AS u, x.kategori FROM ig.yorum y JOIN ig.kullanici k ON k.id = y.kullanici_id
      LEFT JOIN ig.cevap x ON x.yorum_ig_id = y.ig_id AND x.mod = 'golge'
      WHERE NOT y.bizden AND (y.an AT TIME ZONE 'Europe/Istanbul')::date = %s AND y.an < coalesce(%s, now()) - interval '30 minutes'""",
                     (gun, simdi)).fetchall()
    cevap = {r['ig_id'] for r in yeni if r['kategori'] and not r['kategori'].startswith('atla')}
    kapsanan = {r['ig_id'] for r in yeni if r['kategori']}
    farklar = [f'@{r["u"]}: yeni={r["kategori"] or "karar yok"}, eski={"işledi" if r["ig_id"] in eski_islenen else "işlemedi"}'
               for r in yeni if (r['ig_id'] in cevap) != (r['ig_id'] in eski_islenen) and not
               (r['kategori'] or '').startswith('atla')]
    return len(yeni), len(cevap), len(kapsanan & eski_islenen), farklar


def sampiyon_karsilastir(c, gun, eski=None):
    """Pazartesi: yeni sistemin şampiyon listesi ↔ eski sistemin (ig_oto.json 'sampiyon')."""
    if gun.weekday() != 0:
        return None
    hafta = gun.strftime('%G-%V')
    y = c.execute("SELECT liste FROM ig.sampiyon WHERE hafta = %s AND mod = 'golge'", (hafta,)).fetchone()
    e = (_json(ayar.ESKI_OTO_DURUM) if eski is None else eski).get('sampiyon') or {}
    e_liste = [list(x) for x in e.get('liste', [])] if e.get('hafta') == hafta else None
    y_liste = y['liste'] if y else None
    return y_liste, e_liste


def rapor(c, gun):
    satir, uyusmaz = yayin(c, gun)
    e_st, y_st = story_ilk(c, gun)
    ist = sorgular.gun_istatistigi(c, gun) or {}
    ilk = sorgular.ilk_bilenler(c, gun)
    boyut = c.execute("SELECT pg_size_pretty(pg_database_size(current_database())) AS b").fetchone()['b']
    sayac = c.execute('SELECT (SELECT count(*) FROM ig.yorum) AS yorum, (SELECT count(*) FROM ig.deneme) AS deneme, '
                      '(SELECT count(*) FROM ig.kullanici) AS kullanici, (SELECT count(*) FROM ig.medya_metrik) AS metrik').fetchone()
    tut = sum(1 for s in satir if s[4])
    satirlar = [f'🧪 Gölge rapor · {gun:%d.%m}',
                f'Yayın kararları: {tut}/{len(satir)} eski sistemle aynı' + (' ✅' if not uyusmaz else ' ⚠️')]
    satirlar += [f'  • {u}' for u in uyusmaz[:8]]
    if e_st or y_st:
        satirlar.append(f'Story ilk bilen: eski @{e_st or "-"} · yeni @{y_st or "-"}' + (' ✅' if e_st == y_st else ' ⚠️'))
    satirlar.append(f'Bugün: {ist.get("deneyen", 0)} kişi denedi, {ist.get("bilen", 0)} kişi bildi')
    if ilk:
        satirlar.append('İlk bilenler: ' + ', '.join(f'{e} @{u}' for e, u in ilk))
    try:
        from ..icerik import paket
        uyari = paket.oku(ayar.REPO).uyarilar
    except Exception as e:
        uyari = [f'içerik paketi okunamadı: {str(e)[:150]}']
    satirlar += [f'⚠️ {u}' for u in uyari[:5]]
    try:
        from ..oyun import disa_aktar
        ok_o, aciklama = disa_aktar.karsilastir(c)
        satirlar.append(('🎮 Oyun içeriği: ' if ok_o else '⚠️ Oyun içeriği: ') + aciklama)
    except Exception as e:
        satirlar.append(f'⚠️ Oyun içeriği karşılaştırılamadı: {str(e)[:150]}')
    try:
        o = c.execute("SELECT (SELECT count(*) FROM oyuncu.durum) AS toplam, "
                      "(SELECT count(*) FROM oyuncu.durum_gunluk WHERE gun = %s) AS bugun, "
                      "(SELECT max(an) FROM oyuncu.ayna_durumu) AS ayna", (gun,)).fetchone()
        satirlar.append(f'👥 Oyuncular: {o["toplam"]} kişi, o gün {o["bugun"]} kişi oynadı'
                        + (f' · son ayna {o["ayna"].astimezone(ayar.TR):%H:%M}' if o['ayna'] else ' · ayna henüz çalışmadı'))
    except Exception as e:
        satirlar.append(f'⚠️ Oyuncu aynası okunamadı: {str(e)[:150]}')
    try:
        n, nc, ortak, farklar = cevaplar(c, gun)
        if n:
            satirlar.append(f'💬 Yorumlar: {n} yorum · yeni sistem {nc} cevap verirdi' +
                            (' ✅' if not farklar else f' · {len(farklar)} farklı karar ⚠️'))
            satirlar += [f'  • {f}' for f in farklar[:6]]
        sk = sampiyon_karsilastir(c, gun)
        if sk:
            y_l, e_l = sk
            ad = lambda l: ', '.join(f'@{x[0]} {x[1]}p' for x in (l or [])) or 'yok'
            satirlar.append(f'🏆 Şampiyonlar: yeni {ad(y_l)} · eski {ad(e_l) if e_l is not None else "—"}'
                            + (' ✅' if e_l is not None and [x[0] for x in y_l or []] == [x[0] for x in e_l] else ' ⚠️'))
    except Exception as e:
        satirlar.append(f'⚠️ Cevap/şampiyon karşılaştırılamadı: {str(e)[:150]}')
    try:   # zorluk ayarı: son 28 günde format başına bilme oranı (hedef %10–40)
        oneriler = [x for x in sorgular.zorluk_onerisi(c) if x['oneri'] != 'veri az']
        if oneriler:
            satirlar.append('🎚 Zorluk (28 gün): ' + ' · '.join(
                f'{x["grup"]} %{round(100 * x["bilme_orani"])} {x["oneri"]}' for x in oneriler))
    except Exception as e:
        satirlar.append(f'⚠️ Zorluk hesaplanamadı: {str(e)[:150]}')
    satirlar.append(f'Veritabanı: {boyut} · {sayac["yorum"]} yorum, {sayac["deneme"]} deneme, {sayac["kullanici"]} kişi, '
                    f'{sayac["metrik"]} metrik kaydı')
    return '\n'.join(satirlar), not uyusmaz and (e_st == y_st)


def dun(simdi):
    return (simdi.astimezone(ayar.TR) - timedelta(days=1)).date()
