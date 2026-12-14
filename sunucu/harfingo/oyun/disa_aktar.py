"""levels.json'u veritabanından üretir. Gölge dönemde amaç: eski hattın yayınladığıyla bayt bayt aynı gövde.

Günün Şehri: tabandaki 3 bulmaca, ilin gece üretilmiş en son seti varsa onunla değiştirilir (eski birlestir ile aynı).
"""
from . import kaynak as kyn


def govde(c):
    lt, dc = {}, {}
    for r in c.execute("SELECT il_plaka, grup, veri FROM oyun.bulmaca WHERE kaynak='taban' AND aktif AND tur='seviye' "
                       'ORDER BY bolum_sira, grup, sira'):
        tiers = lt.setdefault(str(r['il_plaka']), [])
        while len(tiers) <= r['grup']:
            tiers.append([])
        tiers[r['grup']].append(r['veri'])
    for r in c.execute("SELECT il_plaka, veri FROM oyun.bulmaca WHERE kaynak='taban' AND aktif AND tur='gunun_sehri' "
                       'ORDER BY bolum_sira, sira'):
        dc.setdefault(str(r['il_plaka']), []).append(r['veri'])
    son = {}
    for r in c.execute("""SELECT b.il_plaka, b.veri FROM oyun.bulmaca b
                          JOIN (SELECT il_plaka, max(gecerli_gun) AS gun FROM oyun.bulmaca WHERE kaynak='uretilen' GROUP BY il_plaka) s
                            ON s.il_plaka = b.il_plaka AND s.gun = b.gecerli_gun
                          WHERE b.kaynak='uretilen' ORDER BY b.il_plaka, b.sira"""):
        son.setdefault(str(r['il_plaka']), []).append(r['veri'])
    for plaka, sv in son.items():
        if plaka in dc and len(sv) == 3:
            dc[plaka] = sv
    dd = [r['veri'] for r in c.execute("SELECT veri FROM oyun.bulmaca WHERE kaynak='taban' AND aktif AND tur='gunluk' ORDER BY sira")]
    sozluk = [r['kelime'] for r in c.execute('SELECT kelime FROM oyun.kelime WHERE sozlukte ORDER BY sozluk_sira')]
    out = {'levelTiers': lt, 'dailyCity': dc, 'dailyData': dd, 'dictionary': sozluk}
    for ad in kyn.HAVUZLAR:
        h = [r['kelime'] for r in c.execute('SELECT k.kelime FROM oyun.havuz h JOIN oyun.kelime k ON k.id = h.kelime_id '
                                            'WHERE h.ad = %s ORDER BY h.sira', (ad,))]
        if h:
            out[ad] = h
    return out


def karsilastir(c):
    """(ok, açıklama). Veritabanı gövdesi ↔ eski hattın beklenen gövdesi ↔ yayındaki levels.json."""
    vt = govde(c)
    vt_oz = kyn.govde_ozeti(vt)
    beklenen = kyn.beklenen_govde(kyn.oku_json(kyn.taban_yolu(), {}), kyn.oku_json(kyn.uretilen_yolu(), {}))
    b_oz = kyn.govde_ozeti(beklenen) if beklenen.get('levelTiers') else None
    yayin = kyn.oku_json(kyn.yayindaki_yolu(), None)
    y_oz = yayin.get('hash') if isinstance(yayin, dict) else None
    ok = vt_oz == b_oz and (y_oz is None or y_oz == vt_oz)
    if ok:
        return True, f'veritabanından üretilen levels.json yayındakiyle aynı ({vt_oz}, sürüm {yayin.get("version") if yayin else "-"})'
    farklar = [k for k in kyn.GOVDE if vt.get(k) != beklenen.get(k)]
    return False, f'fark var: veritabanı {vt_oz} · beklenen {b_oz} · yayındaki {y_oz}' + (f' · farklı bölümler: {", ".join(farklar)}' if farklar else '')
