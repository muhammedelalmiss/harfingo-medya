"""Oyuncu tutma analitiği (yalnızca okuma): geri dönüş oranları, kayıp riski, takılma noktaları.

Kaynak: oyuncu.durum (oyuncu başına son durum) ve oyuncu.durum_gunluk (o gün oynayanların gün sonu durumu; tarihçe
14.12.2026'dan itibaren birikir). "Bir oyuncunun ilk günü" = durum_gunluk'taki ilk satırı.
"""
from datetime import timedelta

from .. import ayar

_ILK = "SELECT uid, min(gun) AS ilk FROM oyuncu.durum_gunluk GROUP BY uid"


def geri_donus(c, bugun, gun_sayisi=28):
    """Kohort tablosu: ilk günü d olan oyuncuların kaçı d+1 ve d+7'de oynadı. Gelecekte kalan hücreler None."""
    satirlar = c.execute(f"""
      WITH ilk AS ({_ILK})
      SELECT i.ilk AS gun, count(*) AS yeni,
             count(*) FILTER (WHERE EXISTS (SELECT 1 FROM oyuncu.durum_gunluk g WHERE g.uid = i.uid AND g.gun = i.ilk + 1)) AS d1,
             count(*) FILTER (WHERE EXISTS (SELECT 1 FROM oyuncu.durum_gunluk g WHERE g.uid = i.uid AND g.gun = i.ilk + 7)) AS d7
      FROM ilk i WHERE i.ilk >= %s::date - %s AND i.ilk < %s::date
      GROUP BY i.ilk ORDER BY i.ilk""", (bugun, gun_sayisi, bugun)).fetchall()
    for r in satirlar:
        if r['gun'] + timedelta(days=1) >= bugun:
            r['d1'] = None
        if r['gun'] + timedelta(days=7) >= bugun:
            r['d7'] = None
    return satirlar


def ozet_oran(kohortlar, alan):
    """Ölçülebilen kohortlarda toplam oran (ör. d1 → ertesi gün dönenlerin yüzdesi)."""
    olculen = [r for r in kohortlar if r[alan] is not None]
    yeni = sum(r['yeni'] for r in olculen)
    return (sum(r[alan] for r in olculen) / yeni, yeni) if yeni else (None, 0)


def kayip_riski(c, bugun, en_az=3, en_cok=14):
    """Son en_az–en_cok gün arasında hiç girmemiş oyuncular (geri kazanılabilir olanlar)."""
    return c.execute("""
      SELECT d.uid, d.ad, d.il, i.ad AS il_ad, d.seviye, d.puan, (d.son AT TIME ZONE 'Europe/Istanbul')::date AS son_gun
      FROM oyuncu.durum d LEFT JOIN oyun.il i ON i.plaka = d.il
      WHERE (d.son AT TIME ZONE 'Europe/Istanbul')::date BETWEEN %s::date - %s AND %s::date - %s
      ORDER BY d.seviye DESC NULLS LAST""", (bugun, en_cok, bugun, en_az)).fetchall()


def takilma_noktalari(c, bugun, en_az=3, limit=5):
    """En az N gündür girmeyenlerin bıraktığı yer: (il, seviye) başına kişi sayısı."""
    return c.execute("""
      SELECT d.il, i.ad AS il_ad, d.seviye, count(*) AS kisi
      FROM oyuncu.durum d LEFT JOIN oyun.il i ON i.plaka = d.il
      WHERE (d.son AT TIME ZONE 'Europe/Istanbul')::date <= %s::date - %s AND d.seviye IS NOT NULL
      GROUP BY d.il, i.ad, d.seviye ORDER BY kisi DESC, d.seviye LIMIT %s""", (bugun, en_az, limit)).fetchall()


def aktiflik(c, bugun):
    """Son 7 günde günlük oynayan ortalaması ve önceki 7 günle karşılaştırma."""
    return c.execute("""
      SELECT round(avg(n) FILTER (WHERE gun >= %s::date - 7), 1) AS bu_hafta,
             round(avg(n) FILTER (WHERE gun < %s::date - 7), 1) AS gecen_hafta
      FROM (SELECT gun, count(*) AS n FROM oyuncu.durum_gunluk WHERE gun >= %s::date - 14 AND gun < %s::date GROUP BY gun) x""",
                     (bugun, bugun, bugun, bugun)).fetchone()


def rapor(c, bugun):
    k = geri_donus(c, bugun)
    d1, d1n = ozet_oran(k, 'd1'); d7, d7n = ozet_oran(k, 'd7')
    akt = aktiflik(c, bugun) or {}
    risk = kayip_riski(c, bugun)
    tak = takilma_noktalari(c, bugun)
    toplam = c.execute('SELECT count(*) AS n FROM oyuncu.durum').fetchone()['n']
    s = [f'👥 Haftalık oyuncu raporu · {bugun:%d.%m}',
         f'Toplam {toplam} oyuncu · yeni (28 gün): {sum(r["yeni"] for r in k)}']
    if akt.get('bu_hafta') is not None:
        s.append(f'Günlük oynayan (ort.): bu hafta {akt["bu_hafta"]}' +
                 (f' · geçen hafta {akt["gecen_hafta"]}' if akt.get('gecen_hafta') is not None else ''))
    s.append('Ertesi gün dönen: ' + (f'%{round(100 * d1)} ({d1n} yeni oyuncudan)' if d1 is not None else 'henüz ölçülemedi'))
    s.append('7. gün dönen: ' + (f'%{round(100 * d7)} ({d7n} yeni oyuncudan)' if d7 is not None else 'henüz ölçülemedi'))
    if risk:
        s.append(f'⚠️ Kayıp riski: {len(risk)} oyuncu 3–14 gündür girmedi. En ilerdekiler: ' + ', '.join(
            f'{r["ad"] or "adsız"} (sv {r["seviye"]}, {r["il_ad"] or "-"})' for r in risk[:5]))
    if tak:
        s.append('🧱 Bırakılan yerler (3+ gün): ' + ', '.join(f'{r["il_ad"] or "-"} sv {r["seviye"]}: {r["kisi"]}' for r in tak))
    try:   # bölüm zorluğu (oyun 'bölüm olayları' gönderiyorsa)
        from ..oyun import olay
        zor = olay.zor_bolumler(c)
        if zor:
            s.append('🧗 En zor bölümler (28 gün, ≥5 başlayan): ' + ', '.join(
                (f'{z["bolum"]}' if z['bolum'] else f'Günün Şehri {z["il_ad"] or ""}'.strip())
                + f' %{round(100 * float(z["bitirme_orani"] or 0))} bitirme'
                + (f', {round(z["medyan_sure_sn"] / 60, 1)} dk' if z['medyan_sure_sn'] else '')
                + (f', {z["ort_ipucu"]} ipucu' if z['ort_ipucu'] is not None else '') for z in zor))
    except Exception:
        pass
    return '\n'.join(s)
