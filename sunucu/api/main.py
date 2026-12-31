"""Harfingo içerik servisi.

Uygulama açılışta /v1/manifest'e bakar; içerik sürümü telefondakinden yeniyse
/v1/levels.json'u indirip saklar. Sunucuya ulaşamazsa uygulamanın içindeki kopya kullanılır.
"""
import hashlib, json, os, time
from collections import deque
from pathlib import Path
from fastapi import BackgroundTasks, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

import play

ROOT = Path(os.environ.get('HARFINGO_ICERIK', Path(__file__).resolve().parent.parent / 'icerik'))
app = FastAPI(title='Harfingo', docs_url=None, redoc_url=None, openapi_url=None)

import canli as _canli
from fastapi.responses import StreamingResponse


@app.middleware('http')
async def _istek_olc(request, call_next):
    t0 = time.perf_counter()
    r = await call_next(request)
    if not request.url.path.startswith('/v1/canli'):
        _canli.istek_kaydet(r.status_code, (time.perf_counter() - t0) * 1000)
    return r


@app.get('/v1/canli')
def canli_sayfa(k: str = ''):
    if not _canli.anahtar_dogru(k):
        return PlainTextResponse('yetkisiz', status_code=403)
    return HTMLResponse(_canli.SAYFA, headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer', 'X-Robots-Tag': 'noindex'})


@app.get('/v1/canli/akis')
def canli_akis(k: str = ''):
    if not _canli.anahtar_dogru(k):
        return PlainTextResponse('yetkisiz', status_code=403)
    return StreamingResponse(_canli.akis(), media_type='text/event-stream',
                             headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'})

_cache = {}

def load(name):
    p = ROOT / name
    st = p.stat()
    c = _cache.get(name)
    if c and c['mtime'] == st.st_mtime:
        return c
    raw = p.read_bytes()
    doc = json.loads(raw)
    c = {'mtime': st.st_mtime, 'raw': raw, 'etag': '"' + hashlib.sha256(raw).hexdigest()[:16] + '"', 'doc': doc}
    _cache[name] = c
    return c

@app.get('/health')
def health():
    return {'ok': True, 'time': int(time.time())}

@app.get('/v1/manifest')
def manifest():
    lv = load('levels.json')['doc']
    return JSONResponse({'levels': {'version': lv['version'], 'hash': lv['hash'], 'format': lv['format'],
                                    'url': '/v1/levels.json'}},
                        headers={'Cache-Control': 'no-cache'})

@app.get('/v1/levels.json')
def levels(request: Request):
    c = load('levels.json')
    if request.headers.get('if-none-match') == c['etag']:
        return Response(status_code=304, headers={'ETag': c['etag']})
    return Response(c['raw'], media_type='application/json',
                    headers={'ETag': c['etag'], 'Cache-Control': 'public, max-age=300'})

@app.get('/v1/ayarlar')
def ayarlar():
    try:
        raw = load('ayarlar.json')['raw']
    except (OSError, ValueError):
        raw = b'{}'
    return Response(raw, media_type='application/json', headers={'Cache-Control': 'no-cache'})


@app.get('/v1/instagram/onay')
def instagram_onay():
    try:
        raw = load('instagram_onay.json')['raw']
    except (OSError, ValueError):
        raw = b'{}'
    return Response(raw, media_type='application/json', headers={'Cache-Control': 'no-cache'})


@app.get('/v1/instagram/istatistik')
def instagram_istatistik(k: str = ''):
    """Haftalık planlama görevi için Instagram performansı (son paylaşımlar + takipçi serisi). Anahtarla korunur."""
    import hmac
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
        ig = json.loads(Path('/var/lib/harfingo/pano.json').read_text(encoding='utf-8')).get('instagram') or {}
    except (OSError, ValueError, KeyError):
        return JSONResponse({'hata': 'veri yok'}, status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return JSONResponse({'hata': 'yetkisiz'}, status_code=403)
    try:
        yayin = json.loads(Path('/var/lib/harfingo/ig_yayin.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        yayin = {}
    return JSONResponse({'instagram': ig, 'paylasim_kaydi': {a: v for a, v in yayin.items() if '|' in a},
                         'veritabani': _ig_veritabani()}, headers={'Cache-Control': 'no-store'})


def _ig_veritabani():
    """Veritabanındaki Instagram etkileşimi (zorluk ayarı için). Veritabanı yoksa yalnızca 'hata' alanı döner;
    uç nokta yine çalışır."""
    import sys
    try:
        if '/opt/harfingo/repo/sunucu' not in sys.path:
            sys.path.insert(0, '/opt/harfingo/repo/sunucu')
        from harfingo import ayar as h_ayar, db as h_db
        from harfingo.etkilesim import sorgular as h_s
        with h_db.baglan(h_ayar.DB_DSN + ' connect_timeout=3') as c:
            c.execute("SET statement_timeout = '5s'")
            v = {
                'zorluk': h_s.zorluk_onerisi(c),
                'zorluk_hedefi': {'alt': h_s.HEDEF_ALT, 'ust': h_s.HEDEF_UST, 'en_az_deneyen': h_s.EN_AZ_DENEYEN},
                'bulmacalar': h_s.bulmaca_oranlari(c),
                'format_performansi': h_s.format_performansi(c),
                'takipci_gunluk': c.execute(
                    "SELECT DISTINCT ON (gun) gun, takipci FROM (SELECT (an AT TIME ZONE 'Europe/Istanbul')::date AS gun, an, takipci "
                    "FROM ig.hesap_metrik WHERE an > now() - interval '35 days') x ORDER BY gun, an DESC").fetchall(),
            }
        import decimal
        return json.loads(json.dumps(v, ensure_ascii=False,
                                     default=lambda o: float(o) if isinstance(o, decimal.Decimal) else str(o)))
    except Exception as e:
        return {'hata': f'{type(e).__name__}: {str(e)[:200]}'}


@app.get('/v1/ses-log')
def ses_log(k: str = ''):
    """Seslendirme aracının son kayıtları (Claude'un hata ayıklaması için; anahtarlı, gizli bilgi içermez)."""
    import hmac
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
    except (OSError, ValueError, KeyError):
        return JSONResponse({'hata': 'veri yok'}, status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return JSONResponse({'hata': 'yetkisiz'}, status_code=403)
    try:
        satir = Path('/var/lib/harfingo/ses.log').read_text(encoding='utf-8', errors='replace').splitlines()[-60:]
    except OSError as e:
        satir = [f'kayıt yok: {e}']
    return JSONResponse({'satirlar': satir}, headers={'Cache-Control': 'no-store'})


@app.get('/v1/tutma')
async def tutma(k: str = '', zor: int = 0, saat: int = 0, yeni: int = 0):
    """Oyuncu tutma raporu (geri dönüş, aktiflik, bırakılan yerler, zor bölümler) düz metin; anahtarlı, oyuncu adı yok."""
    import hmac, re as _r
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
    except (OSError, ValueError, KeyError):
        return PlainTextResponse('veri yok', status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return PlainTextResponse('yetkisiz', status_code=403)
    def oku():
        import sys
        from datetime import datetime as _d
        if '/opt/harfingo/repo/sunucu' not in sys.path:
            sys.path.insert(0, '/opt/harfingo/repo/sunucu')
        from harfingo import ayar as h_ayar, db as h_db
        from harfingo.oyuncu import analiz
        with h_db.baglan(h_ayar.DB_DSN + ' connect_timeout=3') as c:
            if saat:   # oynama saatleri ve mod dağılımı (28 gün, İstanbul saati)
                sat = []
                for baslik, ifade in (('SAAT', "extract(hour FROM o.an AT TIME ZONE 'Europe/Istanbul')::int"),
                                      ('GUN (1=Pzt)', "extract(isodow FROM o.an AT TIME ZONE 'Europe/Istanbul')::int"),
                                      ('MOD', 'o.tur')):
                    rows = c.execute(f"""SELECT {ifade} AS k, count(*) FILTER (WHERE o.olay = 'basla') AS basla,
                        count(*) FILTER (WHERE o.olay = 'bitir') AS bitir, count(DISTINCT o.uid) AS kisi
                        FROM oyun.bolum_olay o WHERE o.an > now() - interval '28 days' GROUP BY 1 ORDER BY 1""").fetchall()
                    sat.append(f'== {baslik}: anahtar | başla | bitir | kişi')
                    sat += [' | '.join(str(v) for v in (r.values() if isinstance(r, dict) else r)) for r in rows]
                rows = c.execute("""SELECT (o.an AT TIME ZONE 'Europe/Istanbul')::date AS g, count(DISTINCT o.uid) AS kisi,
                    count(*) FILTER (WHERE o.olay = 'bitir') AS biten FROM oyun.bolum_olay o
                    WHERE o.an > now() - interval '28 days' GROUP BY 1 ORDER BY 1""").fetchall()
                sat.append('== GÜNLÜK: tarih | kişi | biten bölüm')
                sat += [' | '.join(str(v) for v in (r.values() if isinstance(r, dict) else r)) for r in rows]
                return '\n'.join(sat)
            if yeni:   # yeni oyuncu hunisi: ilk olayı son 14 günde olanlar, kaç bölüm bitirdiler, ertesi gün döndüler mi
                rows = c.execute("""
                  WITH ilk AS (SELECT uid, min(an) AS ilk FROM oyun.bolum_olay GROUP BY uid HAVING min(an) > now() - interval '14 days'),
                  k AS (SELECT i.uid, (i.ilk AT TIME ZONE 'Europe/Istanbul')::date AS gun,
                          count(*) FILTER (WHERE o.olay = 'bitir' AND o.tur = 'seviye') AS biten,
                          count(*) FILTER (WHERE o.olay = 'bitir' AND o.tur = 'seviye' AND o.an < i.ilk + interval '1 hour') AS ilk_saat,
                          bool_or((o.an AT TIME ZONE 'Europe/Istanbul')::date > (i.ilk AT TIME ZONE 'Europe/Istanbul')::date) AS dondu,
                          round(extract(epoch FROM max(o.an) FILTER (WHERE o.an < i.ilk + interval '1 hour') - i.ilk) / 60) AS ilk_dk
                        FROM ilk i JOIN oyun.bolum_olay o USING (uid) GROUP BY i.uid, i.ilk)
                  SELECT gun, count(*) AS yeni, count(*) FILTER (WHERE biten >= 1) AS b1, count(*) FILTER (WHERE biten >= 3) AS b3,
                         count(*) FILTER (WHERE biten >= 10) AS b10, count(*) FILTER (WHERE biten >= 30) AS b30,
                         count(*) FILTER (WHERE biten >= 100) AS b100, count(*) FILTER (WHERE dondu) AS dondu,
                         round(avg(ilk_saat), 1) AS ilk_saat_bolum, percentile_cont(0.5) WITHIN GROUP (ORDER BY ilk_dk) AS ilk_oturum_dk
                  FROM k GROUP BY 1 ORDER BY 1""").fetchall()
                sat = ['== YENİ OYUNCU: ilk gün | yeni | ≥1 bölüm | ≥3 | ≥10 | ≥30 | ≥100 | sonraki gün döndü | ilk saatte bölüm (ort) | ilk oturum dk (medyan)']
                sat += [' | '.join(str(v) for v in (r.values() if isinstance(r, dict) else r)) for r in rows]
                rows = c.execute("""
                  WITH ilk AS (SELECT uid FROM oyun.bolum_olay GROUP BY uid HAVING min(an) > now() - interval '5 days')
                  SELECT o.tur, coalesce(o.bolum, '-') AS bolum, o.olay, count(*) AS adet, count(DISTINCT o.uid) AS kisi,
                         round(avg(o.sure_sn)) AS sn, round(avg(o.bulunan), 1) AS bulunan, max(o.toplam) AS toplam,
                         round(avg(o.ipucu), 1) AS ipucu, round(avg(o.yanlis), 1) AS yanlis
                  FROM oyun.bolum_olay o JOIN ilk USING (uid) GROUP BY 1, 2, 3 ORDER BY 5 DESC, 4 DESC LIMIT 40""").fetchall()
                import akis as _akis
                sat.append(_akis.rapor(Path('/var/lib/harfingo')))
                sat.append(_akis.satis_rapor(Path('/var/lib/harfingo')))
                sat.append('== SON 5 GÜNÜN YENİLERİ: tür | bölüm | olay | adet | kişi | ort sn | bulunan | toplam | ipucu | yanlış')
                sat += [' | '.join(str(v) for v in (r.values() if isinstance(r, dict) else r)) for r in rows]
                return '\n'.join(sat)
            if zor:   # bulmaca bazında başlama/bitirme (28 gün, en az 2 başlayan)
                rows = c.execute("""
                  SELECT o.tur, coalesce(o.bolum, '') AS bolum, o.harf_anahtari, max(o.plaka) AS plaka,
                         count(DISTINCT o.uid) FILTER (WHERE o.olay = 'basla') AS baslayan,
                         count(DISTINCT o.uid) FILTER (WHERE o.olay = 'bitir') AS bitiren,
                         count(DISTINCT o.uid) FILTER (WHERE o.olay = 'birak') AS birakan,
                         round(avg(o.sure_sn) FILTER (WHERE o.olay = 'birak')) AS birak_sn,
                         round(avg(o.bulunan) FILTER (WHERE o.olay = 'birak'), 1) AS birak_bulunan,
                         max(o.toplam) AS toplam
                  FROM oyun.bolum_olay o WHERE o.an > now() - interval '28 days'
                  GROUP BY 1, 2, 3 HAVING count(DISTINCT o.uid) FILTER (WHERE o.olay = 'basla') >= 2
                  ORDER BY 5 DESC LIMIT 60""").fetchall()
                return '\n'.join(f"{r['tur']} {r['bolum'] or '-'} plaka={r['plaka']} harf={r['harf_anahtari']} "
                                  f"basla={r['baslayan']} bitir={r['bitiren']} birak={r['birakan']} birak_sn={r['birak_sn']} "
                                  f"birak_bulunan={r['birak_bulunan']}/{r['toplam']}" for r in rows)
            return analiz.rapor(c, _d.now(h_ayar.TR).date())
    try:
        metin = await run_in_threadpool(oku)
    except Exception as e:
        return PlainTextResponse(f'hata: {type(e).__name__}: {str(e)[:200]}')
    metin = _r.sub(r'(Kayıp riski: \d+ oyuncu 3–14 gündür girmedi)\. En ilerdekiler: .*', r'\1.', metin)
    return PlainTextResponse(metin, headers={'Cache-Control': 'no-store'})


@app.get('/v1/hikaye-sonuc')
def hikaye_sonuc(k: str = '', duz: int = 0):
    """Sıfırıncı Hat bölümlerinin yorum sayımı (SOL/SAĞ oyları, ilk doğru 3 Instagram kullanıcı adı). Anahtarlı."""
    import hmac
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
    except (OSError, ValueError, KeyError):
        return JSONResponse({'hata': 'veri yok'}, status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return JSONResponse({'hata': 'yetkisiz'}, status_code=403)
    try:
        d = json.loads(Path('/var/lib/harfingo/hikaye-sonuc.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    if duz:   # düz metin: WebFetch özetleyicisi JSON'u bozmadan aktarabilsin
        satir = [f"BOLUM {n}: SOL={v.get('sol', 0)} SAG={v.get('sag', 0)} DOGRU={v.get('dogru', 0)} YORUM={v.get('yorum', 0)} "
                 f"ILK3={','.join(v.get('ilk3') or []) or '-'} GUNCEL={v.get('guncel', '')}"
                 for n, v in sorted(d.items(), key=lambda x: int(x[0]))]
        return PlainTextResponse('\n'.join(satir) or 'VERI YOK', headers={'Cache-Control': 'no-store'})
    return JSONResponse(d, headers={'Cache-Control': 'no-store'})


@app.get('/v1/denetim')
def guvenlik_denetimi(k: str = ''):
    """Claude'un güvenlik incelemesi için harfingo-denetim çıktısı (anahtarlı; gizli bilgi ve IP içermez)."""
    import hmac
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
    except (OSError, ValueError, KeyError):
        return JSONResponse({'hata': 'veri yok'}, status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return JSONResponse({'hata': 'yetkisiz'}, status_code=403)
    try:
        return Response(Path('/var/lib/harfingo/denetim.json').read_bytes(), media_type='application/json', headers={'Cache-Control': 'no-store'})
    except OSError:
        return JSONResponse({'hata': 'denetim henüz yapılmadı'}, status_code=503)


@app.get('/v1/ic/aliskanlik')
async def ic_aliskanlik(request: Request):
    """Yalnız sunucu içinden: her oyuncunun en çok oynadığı saat (son 30 gün, İstanbul). Kişisel bildirim zamanlaması için."""
    if (request.client is None or request.client.host not in ('127.0.0.1', '::1')) or request.headers.get('x-forwarded-for'):
        return JSONResponse({'hata': 'yalnız yerel'}, status_code=403)
    def oku():
        import sys
        if '/opt/harfingo/repo/sunucu' not in sys.path:
            sys.path.insert(0, '/opt/harfingo/repo/sunucu')
        from harfingo import ayar as h_ayar, db as h_db
        with h_db.baglan(h_ayar.DB_DSN + ' connect_timeout=3') as c:
            rows = c.execute("""
              SELECT uid, mode() WITHIN GROUP (ORDER BY extract(hour FROM an AT TIME ZONE 'Europe/Istanbul')::int) AS saat
              FROM oyun.bolum_olay WHERE an > now() - interval '30 days' GROUP BY uid""").fetchall()
        return {(r['uid'] if isinstance(r, dict) else r[0]): int(r['saat'] if isinstance(r, dict) else r[1]) for r in rows}
    try:
        return JSONResponse(await run_in_threadpool(oku))
    except Exception as e:
        return JSONResponse({'hata': f'{type(e).__name__}'}, status_code=500)


@app.post('/v1/akis')
async def akis_kaydet(request: Request):
    import akis as _akis
    try:
        g = await request.json()
    except Exception:
        return JSONResponse({'ok': False}, status_code=400)
    ok = await run_in_threadpool(_akis.kaydet, Path('/var/lib/harfingo'), g.get('uid'), g.get('adimlar'))
    return JSONResponse({'ok': ok}, status_code=200 if ok else 400)


@app.get('/v1/urunler')
def urunler(k: str = ''):
    """Play'deki uygulama içi ürünler (harfingo-urunler çıktısı; anahtarlı)."""
    import hmac
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
    except (OSError, ValueError, KeyError):
        return JSONResponse({'hata': 'veri yok'}, status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return JSONResponse({'hata': 'yetkisiz'}, status_code=403)
    try:
        return Response(Path('/var/lib/harfingo/urunler.json').read_bytes(), media_type='application/json', headers={'Cache-Control': 'no-store'})
    except OSError:
        return JSONResponse({'hata': 'henüz yok'}, status_code=503)


@app.get('/v1/durum')
def genel_durum(k: str = ''):
    """Claude'un kontrolleri için özet (kullanıcı onayı 12.12.2026; anahtarlı; oyuncu adı/kimliği içermez)."""
    import hmac
    try:
        beklenen = json.loads(Path('/opt/harfingo/repo/instagram/istatistik-anahtar.json').read_text(encoding='utf-8'))['sha256']
        v = json.loads(Path('/var/lib/harfingo/pano.json').read_text(encoding='utf-8'))
    except (OSError, ValueError, KeyError):
        return JSONResponse({'hata': 'veri yok'}, status_code=503)
    if not k or not hmac.compare_digest(hashlib.sha256(k.encode()).hexdigest(), beklenen):
        return JSONResponse({'hata': 'yetkisiz'}, status_code=403)
    oy = v.get('oyuncular') or []
    surumler = {}
    for x in oy:
        if x.get('son', 0) > time.time() - 7 * 86400:
            sv = (x.get('surum') or 'eski/bilinmiyor').split('+')[0]; surumler[sv] = surumler.get(sv, 0) + 1
    return JSONResponse({
        'guncelleme': v.get('guncelleme'), 'oyuncu_ozet': v.get('oyuncu_ozet'), 'oyuncu': v.get('oyuncu'),
        'surumler_7g': surumler,
        'seviyeler': sorted([x['seviye'] for x in oy if x.get('seviye') is not None], reverse=True),
        'canli': v.get('canli'), 'sistem': v.get('sistem'), 'uyarilar': v.get('uyarilar'), 'servisler': v.get('servisler'),
        'satis': {kk: vv for kk, vv in (v.get('satis') or {}).items() if kk != 'son'},
        'olaylar': [o for o in (v.get('olaylar') or [])[:15] if o.get('tur') != 'oyuncu'],
        # anonim hesap listesi (ad/kimlik yok): açılış ve son görülme saati, ilerleme, ad seçmiş mi
        'hesaplar': sorted([{'acilis': time.strftime('%m-%d %H:%M', time.localtime(x.get('katilim', 0) + 3 * 3600 - time.timezone - time.timezone + time.timezone)) if x.get('katilim') else '',
                             'son_dk': int((time.time() - x.get('son', 0)) // 60) if x.get('son') else None,
                             'seviye': x.get('seviye'), 'puan': x.get('puan'), 'adli': bool(x.get('ad')), 'bos': x.get('bos'),
                             'surum': (x.get('surum') or '').split('+')[0]} for x in oy], key=lambda h: h['acilis'], reverse=True),
    }, headers={'Cache-Control': 'no-store'})


TEST_SAYFASI = """<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Harfingo – Test oyuncusu ol</title>
<style>body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0a1f44;color:#fff}
main{max-width:520px;margin:0 auto;padding:28px 20px 40px}h1{font-size:28px;margin:8px 0 4px;color:#f2b632}
p{line-height:1.5;color:#d8e1f2}.adim{background:#13305f;border-radius:18px;padding:18px;margin:16px 0}
.no{display:inline-block;width:30px;height:30px;border-radius:50%;background:#f2b632;color:#3a2200;font-weight:900;text-align:center;line-height:30px;margin-right:8px}
a.btn{display:block;margin-top:12px;background:#f2b632;color:#3a2200;text-decoration:none;font-weight:800;text-align:center;padding:14px;border-radius:14px;font-size:17px}
small{color:#9fb0cf}</style></head><body><main>
<h1>🧩 Harfingo test oyuncusu ol</h1>
<p>Türkiye'nin 81 ilini kelimelerle gezdiren Harfingo'yu herkesten önce oyna. Android telefon ve Google hesabı yeterli; üç adım, bir dakika.</p>
<div class="adim"><span class="no">1</span><b>Test grubuna katıl</b><p>Açılan sayfada telefondaki Google hesabınla <b>“Gruba katıl”</b>a bas. Grup üyeleri birbirini göremez, sana e-posta gelmez.</p>
<a class="btn" data-git="grup" href="/git/grup" target="_blank" rel="noopener">Gruba katıl</a></div>
<div class="adim"><span class="no">2</span><b>Test kullanıcısı ol</b><p>Gruba katıldıktan sonra <b>2-3 dakika bekle</b> (Google'ın seni tanıması için), sonra bu sayfaya dönüp <b>“Test kullanıcısı ol”</b>a bas.</p>
<a class="btn" data-git="test" href="/git/test" target="_blank" rel="noopener">Test kullanıcısı ol</a></div>
<div class="adim"><span class="no">3</span><b>Oyunu indir</b><p>Google Play'den Harfingo'yu indir ve oyna. Görüşlerini Instagram'da <b>@harfingo</b>'ya yazabilirsin.</p>
<a class="btn" data-git="indir" href="/git/indir" target="_blank" rel="noopener">Google Play'de aç</a></div>
<small>“Uygulama bulunamadı” görürsen 1. adımdaki hesabın Play Store'daki hesapla aynı olduğundan emin ol ve birkaç dakika sonra tekrar dene.</small>
</main><script>(function(){var d=(new URLSearchParams(location.search).get('d')||'').replace(/[^a-z0-9-]/gi,'').slice(0,24);
if(d)document.querySelectorAll('a[data-git]').forEach(function(a){a.href='/git/'+a.dataset.git+'?d='+d;});})();</script></body></html>"""

# ---------------- davet hunisi: sayfa görüntüleme → düğme tıklamaları (davet koduna göre) ----------------
_GIT = {'grup': 'https://groups.google.com/g/harfingo-test', 'test': 'https://play.google.com/apps/testing/com.harfingo.harfingo',
        'indir': 'https://play.google.com/store/apps/details?id=com.harfingo.harfingo'}


def _huni(adim, d):
    import re, sqlite3
    d = re.sub(r'[^a-z0-9-]', '', (d or '').lower())[:24] or '-'
    try:
        c = sqlite3.connect(Path(os.environ.get('STATE_DIRECTORY', '/var/lib/harfingo')) / 'huni.db', timeout=5)
        c.execute('CREATE TABLE IF NOT EXISTS huni(gun TEXT, adim TEXT, davet TEXT, sayi INT, PRIMARY KEY(gun, adim, davet))')
        c.execute("INSERT INTO huni VALUES(date('now', '+3 hours'), ?, ?, 1) ON CONFLICT(gun, adim, davet) DO UPDATE SET sayi = sayi + 1", (adim, d))
        c.commit(); c.close()
    except Exception as e:
        print('huni:', e, flush=True)


def _insan(request):
    ua = request.headers.get('user-agent', '').lower()
    return ua and not any(b in ua for b in ('bot', 'crawler', 'spider', 'preview', 'facebookexternalhit', 'whatsapp', 'telegram'))


@app.get('/test', response_class=HTMLResponse)
async def test_sayfasi(request: Request, d: str = ''):
    if _insan(request):
        await run_in_threadpool(_huni, 'sayfa', d)
    return HTMLResponse(TEST_SAYFASI, headers={'Cache-Control': 'no-store'})


@app.get('/git/{hedef}')
async def git(hedef: str, request: Request, d: str = ''):
    from fastapi.responses import RedirectResponse
    if hedef not in _GIT:
        return JSONResponse({'hata': 'yok'}, status_code=404)
    if _insan(request):
        await run_in_threadpool(_huni, hedef, d)
    return RedirectResponse(_GIT[hedef], status_code=302)


ADMOB_CID = '879037817226-6jn2lbvl9ukuq17g701ugqfht57utm56.apps.googleusercontent.com'


@app.get('/admob-baglan')
def admob_baglan():
    """harfingo-admob-kur için kısa adres: Google izin sayfasına yönlendirir (istemci kimliği gizli değildir)."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse('https://accounts.google.com/o/oauth2/v2/auth?client_id=' + ADMOB_CID +
                            '&redirect_uri=http%3A%2F%2Flocalhost&response_type=code'
                            '&scope=https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fadmob.readonly&access_type=offline&prompt=consent')


PANO_HTML = Path(__file__).with_name('pano.html')
PANO_VERI = Path(os.environ.get('HARFINGO_PANO', '/var/lib/harfingo/pano.json'))


@app.get('/admin/pano', response_class=HTMLResponse)
def pano():
    return HTMLResponse(PANO_HTML.read_text(encoding='utf-8'), headers={'Cache-Control': 'no-store'})


@app.get('/admin/api/pano')
def pano_veri():
    try:
        return Response(PANO_VERI.read_bytes(), media_type='application/json', headers={'Cache-Control': 'no-store'})
    except OSError:
        return JSONResponse({'hata': 'pano verisi henüz yok'}, status_code=503, headers={'Cache-Control': 'no-store'})


@app.get('/admin/', response_class=HTMLResponse)
def admin():
    lv = load('levels.json')['doc']
    n = sum(len(t) for tiers in lv['levelTiers'].values() for t in tiers)
    rows = ''.join(f"<tr><td>{plate}</td><td>{sum(len(t) for t in tiers)}</td></tr>" for plate, tiers in sorted(lv['levelTiers'].items(), key=lambda x: int(x[0])))
    return f"""<!doctype html><meta charset=utf-8><title>Harfingo yönetim</title>
<style>body{{font-family:system-ui;margin:2rem;max-width:720px}}td,th{{padding:4px 12px;border-bottom:1px solid #ddd}}</style>
<p><a href=\"/admin/pano\" style=\"font-size:18px\">📊 Canlı panoyu aç</a></p>
<h1>Harfingo içerik</h1>
<p>Sürüm <b>{lv['version']}</b> · özet <code>{lv['hash']}</code></p>
<p>{len(lv['levelTiers'])} il · {n} seviye · {len(lv['dailyData'])} günlük bulmaca · {len(lv['dictionary'])} sözlük kelimesi</p>
<table><tr><th>Plaka</th><th>Seviye</th></tr>{rows}</table>"""


# --- Google Play satın alma bildirimleri (Pub/Sub push) ------------------------
# Pub/Sub her isteği Google imzalı bir kimlik belirteciyle (OIDC) gönderir; yalnızca
# bizim push servis hesabımızın imzaladığı ve bu adrese yönelik istekler kabul edilir.
RTDN_AUDIENCE = os.environ.get('RTDN_AUDIENCE', 'https://49-12-226-254.sslip.io/v1/play/rtdn')
RTDN_SA = os.environ.get('RTDN_SA', 'harfingo-rtdn-push@harfingo-8c06e.iam.gserviceaccount.com')
PAKET = 'com.harfingo.harfingo'
_gorulen = deque(maxlen=500)
_greq = None


def _dogrula(yetki: str) -> bool:
    global _greq
    if not yetki.startswith('Bearer '):
        return False
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as greq
        _greq = _greq or greq.Request()
        c = id_token.verify_oauth2_token(yetki[7:], _greq, audience=RTDN_AUDIENCE)
        return c.get('email') == RTDN_SA and c.get('email_verified') is True
    except Exception:
        return False


@app.post('/v1/play/rtdn')
async def rtdn(request: Request, arka: BackgroundTasks):
    if not _dogrula(request.headers.get('authorization', '')):
        return Response(status_code=403)
    try:
        mid, veri = play.coz(await request.json())
    except Exception as e:
        print(f'rtdn: çözülemeyen mesaj: {e}', flush=True)
        return Response(status_code=204)  # bozuk mesaj: tekrar gönderilmesin
    if veri.get('packageName') not in (None, PAKET) or (mid and mid in _gorulen):
        return Response(status_code=204)
    _gorulen.append(mid)
    kayit, metin = play.kayit_ve_metin(veri)
    print(f'rtdn: {mid} {kayit or list(veri)}', flush=True)
    if kayit:
        arka.add_task(play.zenginlestir, veri, kayit, metin)
    return Response(status_code=204)


# --- Uygulamanın satın almayı teslim etmeden önce sorduğu doğrulama ------------
_istekler = {}


# ---------------- oyuncu ilerlemesi ve görüşler ----------------
import re as _re, sqlite3 as _sqlite3
_DURUM_DIR = Path(os.environ.get('STATE_DIRECTORY', '/var/lib/harfingo'))
_UID = _re.compile(r'^[A-Za-z0-9]{10,128}$')
_gorus_say = {}


def _odb():
    c = _sqlite3.connect(_DURUM_DIR / 'oyuncu_durum.db', timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS durum(uid TEXT PRIMARY KEY, ad TEXT, il INT, seviye INT, kelime INT, puan INT, surum TEXT, son REAL)')
    # ilk görülme (ertesi gün hediyesi bildirimi için); tablo ilk kez kurulurken eski oyuncular 0 ile işaretlenir
    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ilk'").fetchone():
        c.execute('CREATE TABLE IF NOT EXISTS ilk(uid TEXT PRIMARY KEY, zaman REAL)')
        c.execute('INSERT OR IGNORE INTO ilk SELECT uid, 0 FROM durum')
        c.commit()
    return c


def _sayi(v, ust):
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= ust else None


_olay_sayaci = {}


@app.post('/v1/oyun/olay')
async def oyun_olay(request: Request):
    """Bölüm olayları (başla / bitir / bırak): bölüm zorluk ölçümü. Toplu gelir (istek başına en çok 50 olay).
    Kişisel veri yok: misafir kimliği + bölüm + süre/ipucu/yanlış sayıları. Veritabanı yoksa sessizce düşer."""
    govde = await request.body()
    if len(govde) > 32 * 1024:
        return JSONResponse({'ok': False}, status_code=413)
    try:
        import sys
        if '/opt/harfingo/repo/sunucu' not in sys.path:
            sys.path.insert(0, '/opt/harfingo/repo/sunucu')
        from harfingo.oyun import olay as h_olay
        uid, _, satirlar = h_olay.dogrula(json.loads(govde))
    except Exception:
        return JSONResponse({'ok': False}, status_code=400)
    # oyuncu başına saatte en çok 600 olay (işçi başına)
    saat = int(time.time() // 3600)
    anahtar = (uid, saat)
    if _olay_sayaci.get(anahtar, 0) + len(satirlar) > 600:
        return JSONResponse({'ok': False}, status_code=429)
    _olay_sayaci[anahtar] = _olay_sayaci.get(anahtar, 0) + len(satirlar)
    if len(_olay_sayaci) > 20000:
        for k in [k for k in _olay_sayaci if k[1] < saat]:
            _olay_sayaci.pop(k, None)

    def yaz():
        from harfingo import ayar as h_ayar, db as h_db
        with h_db.baglan(h_ayar.DB_DSN + ' connect_timeout=3') as c:
            n = h_olay.yaz(c, satirlar); c.commit()
            return n
    try:
        n = await run_in_threadpool(yaz)
    except Exception:
        return JSONResponse({'ok': False})
    return JSONResponse({'ok': True, 'n': n})


@app.post('/v1/oyuncu/nabiz')
async def oyuncu_nabiz(request: Request):
    """Oyun açılınca/bölüm bitince ilerleme (5 dk'da en fazla bir). Pano ve /oyuncular için; kişisel veri yok."""
    try:
        g = await request.json()
    except Exception:
        return JSONResponse({'ok': False}, status_code=400)
    uid = str(g.get('uid', ''))
    if not _UID.match(uid):
        return JSONResponse({'ok': False}, status_code=400)
    satir = (uid, str(g.get('ad', ''))[:16], _sayi(g.get('il'), 81), _sayi(g.get('seviye'), 100000), _sayi(g.get('kelime'), 10**7),
             _sayi(g.get('puan'), 10**9), str(g.get('surum', ''))[:24], time.time())
    def yaz():
        c = _odb(); c.execute('INSERT OR REPLACE INTO durum VALUES(?,?,?,?,?,?,?,?)', satir)
        c.execute('INSERT OR IGNORE INTO ilk VALUES(?,?)', (uid, satir[7])); c.commit(); c.close()
    await run_in_threadpool(yaz)
    # Memleket yarışı: yalnızca kimliği doğrulanmış nabızlar sayılır
    yetki = request.headers.get('authorization', '')
    if yetki:
        dogru = await run_in_threadpool(_firebase_uid, yetki)
        if dogru == uid:
            await run_in_threadpool(_memleket.kaydet, _DURUM_DIR, uid, satir[2], satir[5])
    return JSONResponse({'ok': True})


# ---------------- Düello Arenası (kurallar api/arena.py) ----------------
import arena as _arena


async def _arena_uid(request):
    return await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))


@app.get('/v1/arena')
async def arena_durum(request: Request):
    uid = await _arena_uid(request)
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    return JSONResponse({'ok': True, **(await run_in_threadpool(_arena.durum, _DURUM_DIR, uid))}, headers={'Cache-Control': 'no-store'})


@app.post('/v1/arena/basla')
async def arena_basla(request: Request):
    uid = await _arena_uid(request)
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    try:
        g = await request.json()
    except Exception:
        g = {}
    ad = ''.join(ch for ch in str(g.get('ad') or '') if ch.isprintable()).strip()[:16]
    return JSONResponse(await run_in_threadpool(_arena.basla, _DURUM_DIR, uid, ad, _sayi(g.get('il'), 81) or 0),
                        headers={'Cache-Control': 'no-store'})


@app.post('/v1/arena/bitir')
async def arena_bitir(request: Request):
    uid = await _arena_uid(request)
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    try:
        g = await request.json()
    except Exception:
        g = {}
    kel = g.get('kelimeler') if isinstance(g.get('kelimeler'), list) else []
    bul = g.get('bulmaca') if isinstance(g.get('bulmaca'), str) else None
    r = await run_in_threadpool(_arena.bitir, _DURUM_DIR, uid, str(g.get('mac') or ''), _sayi(g.get('puan'), 5000) or 0, kel, bul,
                                _sayi(g.get('bot_puan'), 5000) or 0)
    if r.get('ok') and r.get('sonuc') == 'kazandi' and not r.get('tekrar') and r.get('il'):
        try:   # galibiyet memleketine puan yazar
            await run_in_threadpool(_memleket.ek_ekle, _DURUM_DIR, uid, int(r['il']), 25, 'arena:' + str(g.get('mac'))[:32])
        except Exception:
            pass
    r.pop('il', None)
    return JSONResponse(r)


# ---------------- Akşam Yarışı (kurallar api/yaris.py) ----------------
import yaris as _yaris
_YARIS_ONBELLEK = [0.0, None]


def _oyuncu_bilgi(uid):
    try:
        c = _odb(); r = c.execute('SELECT ad, il FROM durum WHERE uid = ?', (uid,)).fetchone(); c.close()
        return (r[0], r[1]) if r else ('', 0)
    except Exception:
        return ('', 0)


@app.get('/v1/yaris')
async def yaris_durum():
    if time.time() - _YARIS_ONBELLEK[0] > 10:
        _YARIS_ONBELLEK[:] = [time.time(), await run_in_threadpool(_yaris.durum, _DURUM_DIR)]
    return JSONResponse({'ok': True, **_YARIS_ONBELLEK[1]}, headers={'Cache-Control': 'no-store'})


@app.post('/v1/yaris/baslat')
async def yaris_baslat(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    ad, il = await run_in_threadpool(_oyuncu_bilgi, uid)
    try:
        g = await request.json()
    except Exception:
        g = {}
    if not ad and isinstance(g.get('ad'), str):
        ad = ''.join(ch for ch in g['ad'] if ch.isprintable()).strip()[:16]
    if not il:
        il = _sayi(g.get('il'), 81) or 0
    r = await run_in_threadpool(_yaris.baslat, _DURUM_DIR, load('levels.json')['doc'], uid, ad, il)
    if not r or not r.get('bulmaca'):
        return JSONResponse({'ok': False, 'mesaj': 'Yarış şu an açık değil. Her akşam 21:00-21:15 arası!'})
    return JSONResponse({'ok': True, **r}, headers={'Cache-Control': 'no-store'})


@app.post('/v1/yaris/bitir')
async def yaris_bitir(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    try:
        g = await request.json()
    except Exception:
        g = {}
    r = await run_in_threadpool(_yaris.bitir, _DURUM_DIR, load('levels.json')['doc'], uid, g.get('kelimeler') or [], _sayi(g.get('ipucu'), 50) or 0)
    return JSONResponse(r)


# ---------------- Arkadaşlar (kurallar api/arkadas.py) ----------------
import arkadas as _ark


async def _ark_cagir(request: Request, islev, *alanlar):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    g = await _govde(request) if request.method == 'POST' else {}
    deg = [(g.get(a) if isinstance(g.get(a), str) else '')[:20] for a in alanlar]
    if islev is _ark.ekle or islev is _ark.liste:
        _davet_kodu_hazirla = getattr(_odul, 'davet_bilgisi', None)
        if _davet_kodu_hazirla:
            await run_in_threadpool(_davet_kodu_hazirla, _DURUM_DIR, uid)
    return JSONResponse(await run_in_threadpool(islev, _DURUM_DIR, uid, *deg), headers={'Cache-Control': 'no-store'})


@app.get('/v1/arkadas')
async def ark_liste(request: Request):
    return await _ark_cagir(request, _ark.liste)


@app.post('/v1/arkadas/ekle')
async def ark_ekle(request: Request):
    return await _ark_cagir(request, _ark.ekle, 'kod')


@app.post('/v1/arkadas/sil')
async def ark_sil(request: Request):
    return await _ark_cagir(request, _ark.sil, 'kod')


@app.post('/v1/arkadas/hediye')
async def ark_hediye(request: Request):
    return await _ark_cagir(request, _ark.hediye_gonder, 'kod')


@app.post('/v1/arkadas/hediye-al')
async def ark_hediye_al(request: Request):
    return await _ark_cagir(request, _ark.hediye_al)


@app.post('/v1/arkadas/meydan')
async def ark_meydan(request: Request):
    return await _ark_cagir(request, _ark.meydan_oku, 'kod', 'duello', 'mod')


@app.post('/v1/arkadas/meydan-sil')
async def ark_meydan_sil(request: Request):
    return await _ark_cagir(request, _ark.meydan_sil, 'duello')


# ---------------- Türkiye Ne Diyor? (kurallar api/tnd.py) ----------------
import tnd as _tnd


async def _govde(request):
    try:
        g = await request.json()
        return g if isinstance(g, dict) else {}
    except Exception:
        return {}


@app.get('/v1/tnd')
async def tnd_durum(request: Request):
    uid = ''
    if request.headers.get('authorization'):
        uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', '')) or ''
    return JSONResponse(await run_in_threadpool(_tnd.durum, _DURUM_DIR, uid), headers={'Cache-Control': 'no-store'})


@app.post('/v1/tnd/cevap')
async def tnd_cevap(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    g = await _govde(request)
    gun = g.get('gun') if isinstance(g.get('gun'), str) else ''
    metin = g.get('metin') if isinstance(g.get('metin'), str) else ''
    return JSONResponse(await run_in_threadpool(_tnd.cevap_yaz, _DURUM_DIR, uid, gun[:10], metin[:60]))


@app.post('/v1/tnd/skor')
async def tnd_skor(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False}, status_code=401)
    g = await _govde(request)
    gun = g.get('gun') if isinstance(g.get('gun'), str) else ''
    return JSONResponse(await run_in_threadpool(_tnd.skor_yaz, _DURUM_DIR, uid, gun[:10], _sayi(g.get('puan'), 100) or 0))


# ---------------- Haftanın Şifresi (kurallar api/sifre.py) ----------------
import sifre as _sifre


@app.get('/v1/sifre')
async def sifre_durum(request: Request):
    uid = ''
    if request.headers.get('authorization'):
        uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', '')) or ''
    r = await run_in_threadpool(_sifre.durum, _DURUM_DIR, uid)
    return JSONResponse({'ok': True, **r}, headers={'Cache-Control': 'no-store'})


@app.post('/v1/sifre/tahmin')
async def sifre_tahmin(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı.'}, status_code=401)
    try:
        g = await request.json()
    except Exception:
        g = {}
    hafta = g.get('hafta') if isinstance(g.get('hafta'), str) else ''
    metin = g.get('tahmin') if isinstance(g.get('tahmin'), str) else ''
    r = await run_in_threadpool(_sifre.tahmin, _DURUM_DIR, uid, hafta[:12], metin[:20])
    if r.get('dogru') and not r.get('zaten'):
        _, il = await run_in_threadpool(_oyuncu_bilgi, uid)
        if il:
            try:
                await run_in_threadpool(_memleket.ek_ekle, _DURUM_DIR, uid, il, _sifre.MEMLEKET_PUAN, 'sifre')
            except Exception:
                pass
    return JSONResponse(r, headers={'Cache-Control': 'no-store'})


# ---------------- Memleketin için oyna (kurallar api/memleket.py) ----------------
import memleket as _memleket
_MEM_ONBELLEK = {}


@app.get('/v1/memleket')
async def memleket_durum(il: int = 0):
    if not (0 <= il <= 81):
        return JSONResponse({'ok': False}, status_code=400)
    k = _MEM_ONBELLEK.get(il)
    if not k or time.time() - k[0] > 30:
        k = (time.time(), await run_in_threadpool(_memleket.durum, _DURUM_DIR, il)); _MEM_ONBELLEK[il] = k
    return JSONResponse({'ok': True, **k[1]}, headers={'Cache-Control': 'no-store'})


# ---------------- Bulut kaydı: Google ile bağlanan oyuncunun ilerlemesi ----------------
# Oyun, Firebase kimlik belirteciyle (ID token) ilerlemesini gönderir; yalnızca kendi kaydını okuyup yazabilir.
# Yeni telefonda/yeniden kurulumda "Google ile giriş" aynı Firebase hesabını açar ve kayıt buradan geri yüklenir.
FIREBASE_PROJE = os.environ.get('FIREBASE_PROJE', 'harfingo-8c06e')
_KAYIT_UST = 256 * 1024


def _firebase_uid(yetki: str):
    global _greq
    if not yetki.startswith('Bearer '):
        return None
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as greq
        _greq = _greq or greq.Request()
        c = id_token.verify_firebase_token(yetki[7:], _greq, audience=FIREBASE_PROJE)
        uid = c.get('user_id') or c.get('sub')
        return uid if uid and _UID.match(uid) else None
    except Exception as e:
        print(f'kayit: kimlik dogrulanamadi: {type(e).__name__}: {str(e)[:160]}', flush=True)
        return None


def _kdb():
    c = _sqlite3.connect(_DURUM_DIR / 'kayit.db', timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS kayit(uid TEXT PRIMARY KEY, veri TEXT, seviye INT, puan INT, surum TEXT, zaman REAL)')
    return c


@app.put('/v1/kayit')
async def kayit_yaz(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False}, status_code=401)
    govde = await request.body()
    if len(govde) > _KAYIT_UST:
        return JSONResponse({'ok': False}, status_code=413)
    try:
        g = json.loads(govde)
        veri = g['veri']
        if not isinstance(veri, dict):
            raise ValueError
    except Exception:
        return JSONResponse({'ok': False}, status_code=400)
    satir = (uid, json.dumps(veri, ensure_ascii=False, separators=(',', ':')), _sayi(g.get('seviye'), 100000),
             _sayi(g.get('puan'), 10**9), str(g.get('surum', ''))[:24], time.time())
    def yaz():
        c = _kdb()
        yeni = c.execute('SELECT 1 FROM kayit WHERE uid = ?', (uid,)).fetchone() is None
        c.execute('INSERT OR REPLACE INTO kayit VALUES(?,?,?,?,?,?)', satir); c.commit()
        toplam = c.execute('SELECT count(*) FROM kayit').fetchone()[0]; c.close()
        return yeni, toplam
    yeni, toplam = await run_in_threadpool(yaz)
    if yeni:  # ilk yedek = oyuncu Google ile kaydoldu
        await run_in_threadpool(play.telegram, f'☁️ Google ile kayıt: yeni oyuncu ({satir[2]}. seviye). Toplam {toplam} kayıtlı oyuncu.')
    return JSONResponse({'ok': True, 'zaman': satir[-1]})


@app.get('/v1/kayit')
async def kayit_oku(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False}, status_code=401)
    def oku():
        c = _kdb(); r = c.execute('SELECT veri, seviye, puan, zaman FROM kayit WHERE uid = ?', (uid,)).fetchone(); c.close(); return r
    r = await run_in_threadpool(oku)
    if not r:
        return JSONResponse({'ok': False, 'yok': True}, status_code=404)
    return JSONResponse({'ok': True, 'veri': json.loads(r[0]), 'seviye': r[1], 'puan': r[2], 'zaman': r[3]},
                        headers={'Cache-Control': 'no-store'})


# ---------------- Ödül kodları ve arkadaş daveti (kurallar api/odul.py) ----------------
import odul as _odul
_KOD_DENEME = {}


@app.get('/v1/davet')
async def davet_bilgi(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False}, status_code=401)
    b = await run_in_threadpool(_odul.davet_bilgisi, _DURUM_DIR, uid)
    return JSONResponse({'ok': True, **b}, headers={'Cache-Control': 'no-store'})


@app.post('/v1/odul/al')
async def davet_odul_al(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False}, status_code=401)
    r = await run_in_threadpool(_odul.odul_al, _DURUM_DIR, uid)
    # Memleket ödülleri yalnızca bunu tanıyan sürüme verilir (eski sürüm altını eklemez, ödül boşa gider)
    mem = await run_in_threadpool(_memleket.odul_al, _DURUM_DIR, uid) if request.query_params.get('memleket') == '1' else []
    r['memleket'] = mem
    if mem:
        await run_in_threadpool(play.telegram, f'🏙️ Memleket ödülü alındı: +{sum(m["altin"] for m in mem)} altın ({", ".join(m["il"] for m in mem)})')
    if r['altin']:
        await run_in_threadpool(play.telegram, f'🤝 Davet ödülü verildi: +{r["altin"]} altın · getirdikleri: {", ".join(a or "?" for a in r["adlar"])}')
    return JSONResponse({'ok': True, **r})


@app.post('/v1/kod')
async def kod_gir(request: Request):
    uid = await run_in_threadpool(_firebase_uid, request.headers.get('authorization', ''))
    if not uid:
        return JSONResponse({'ok': False, 'mesaj': 'Oturum doğrulanamadı, biraz sonra tekrar dene.'}, status_code=401)
    gun = time.strftime('%Y-%m-%d'); k = (uid, gun)
    _KOD_DENEME[k] = _KOD_DENEME.get(k, 0) + 1
    if _KOD_DENEME[k] > 15:   # kod tahmin etmeye karşı
        return JSONResponse({'ok': False, 'mesaj': 'Bugün çok fazla deneme yaptın, yarın tekrar dene.'}, status_code=429)
    try:
        g = await request.json()
    except Exception:
        g = {}
    r = await run_in_threadpool(_odul.kod_kullan, _DURUM_DIR, uid, str(g.get('kod', '')), _sayi(g.get('seviye'), 100000) or 0)
    if r.get('ok'):
        if r['tur'] == 'davet':
            await run_in_threadpool(play.telegram, f'🤝 Yeni davet: {r.get("davetci") or "bir oyuncu"} bir arkadaşını getirdi (+{r["altin"]} altın hediye)')
        else:
            await run_in_threadpool(play.telegram, f'🎟️ Ödül kodu kullanıldı: +{r["altin"]} altın')
    return JSONResponse(r)


@app.post('/v1/geribildirim')
async def geribildirim(request: Request):
    """Oyun içi "Görüş bildir": dosyaya yazılır ve Telegram'a iletilir (oyuncu başına günde en fazla 5)."""
    try:
        g = await request.json()
    except Exception:
        return JSONResponse({'ok': False}, status_code=400)
    uid = str(g.get('uid', ''))[:128]; metin = str(g.get('metin', '')).strip()[:1000]
    yildiz = _sayi(g.get('yildiz'), 5) or 0
    if not metin and not yildiz:
        return JSONResponse({'ok': False}, status_code=400)
    gun = time.strftime('%Y-%m-%d'); k = (uid or request.client.host if request.client else '?', gun)
    _gorus_say[k] = _gorus_say.get(k, 0) + 1
    if _gorus_say[k] > 5:
        return JSONResponse({'ok': False}, status_code=429)
    if len(_gorus_say) > 10000:
        _gorus_say.clear()
    kayit = {'zaman': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'uid': uid[:6], 'ad': str(g.get('ad', ''))[:16],
             'seviye': _sayi(g.get('seviye'), 100000), 'yildiz': yildiz, 'metin': metin, 'surum': str(g.get('surum', ''))[:24]}
    def yaz():
        with open(_DURUM_DIR / 'geribildirim.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + '\n')
    await run_in_threadpool(yaz)
    yildizlar = '⭐' * yildiz if yildiz else ''
    await run_in_threadpool(play.telegram, f'💬 Oyuncu görüşü {yildizlar}\n{kayit["ad"] or "(ad yok)"} · {kayit["seviye"] or 0}. seviye · sürüm {kayit["surum"] or "?"}'
                            + (f'\n\n{metin}' if metin else ''))
    return JSONResponse({'ok': True})


_hata_say = {}


@app.post('/v1/hata')
async def hata(request: Request):
    """Oyunun bildirdiği işlev hatası (ör. Google ile kayıt): günlüğe yazılır, Telegram'a iletilir.
    Kişisel veri yok: alan, hata kodu, kısa açıklama, sürüm. Oyuncu başına günde 3, toplam günde 30."""
    try:
        g = await request.json()
    except Exception:
        return JSONResponse({'ok': False}, status_code=400)
    alan = _re.sub(r'[^a-z_]', '', str(g.get('alan', '')))[:24]
    kod = str(g.get('kod', ''))[:64]; detay = str(g.get('detay', ''))[:300]; surum = str(g.get('surum', ''))[:24]
    uid = str(g.get('uid', ''))[:128]
    if not alan:
        return JSONResponse({'ok': False}, status_code=400)
    gun = time.strftime('%Y-%m-%d')
    if alan == 'reklam':
        # Reklam izlenemedi: tek tek Telegram'a gitmez, sayılıp sabah özetine girer (harfingo-ozet).
        if not _UID.match(uid):
            return JSONResponse({'ok': False}, status_code=400)
        for k, sinir in (((uid, gun, 'reklam'), 10), (('*', gun, 'reklam'), 1000)):
            _hata_say[k] = _hata_say.get(k, 0) + 1
            if _hata_say[k] > sinir:
                return JSONResponse({'ok': False}, status_code=429)
        def yaz():
            c = _odb()
            try:
                c.execute('CREATE TABLE IF NOT EXISTS reklam_hata(zaman REAL, uid TEXT, kod TEXT, surum TEXT, detay TEXT)')
                c.execute('DELETE FROM reklam_hata WHERE zaman < ?', (time.time() - 30 * 86400,))
                c.execute('INSERT INTO reklam_hata VALUES(?,?,?,?,?)', (time.time(), uid, kod, surum, detay))
                c.commit()
            finally:
                c.close()
        await run_in_threadpool(yaz)
        return JSONResponse({'ok': True})
    for k, sinir in (((uid or '?', gun), 3), (('*', gun), 30)):
        _hata_say[k] = _hata_say.get(k, 0) + 1
        if _hata_say[k] > sinir:
            return JSONResponse({'ok': False}, status_code=429)
    if len(_hata_say) > 10000:
        _hata_say.clear()
    print(f'hata: {alan} {kod} {surum} {detay}', flush=True)
    await run_in_threadpool(play.telegram, f'⚠️ Oyunda hata: {alan}\nkod: {kod or "?"} · sürüm {surum or "?"}' + (f'\n{detay}' if detay else ''))
    return JSONResponse({'ok': True})


@app.post('/v1/play/dogrula')
async def dogrula(request: Request):
    ip = request.headers.get('x-forwarded-for', request.client.host if request.client else '?').split(',')[0].strip()
    simdi = time.time()
    son = [t for t in _istekler.get(ip, []) if simdi - t < 60]
    if len(son) >= 30:
        return JSONResponse({'durum': 'bilinmiyor'}, status_code=429)
    _istekler[ip] = son + [simdi]
    if len(_istekler) > 5000:
        _istekler.clear()
    try:
        g = await request.json()
        sku, token, uid = str(g['sku'])[:64], str(g['token'])[:1000], str(g.get('uid', ''))[:128]
    except Exception:
        return JSONResponse({'durum': 'gecersiz', 'neden': 'istek'}, status_code=400)
    if not play.play_hazir():
        return JSONResponse({'durum': 'bilinmiyor'}, status_code=503)
    try:
        sonuc = await run_in_threadpool(play.dogrula, sku, token, uid)
    except Exception as e:
        print(f'dogrula: Play sorgusu başarısız: {type(e).__name__}: {e}', flush=True)
        return JSONResponse({'durum': 'bilinmiyor'}, status_code=503)
    print(f'dogrula: {sku} {sonuc}', flush=True)
    if sonuc.get('durum') == 'gecersiz':
        nedenler = {'urun': 'ürün sunucunun listesinde yok', 'play': 'Play bu satın alma belirtecini tanımadı',
                    'iptal': 'satın alma iptal edilmiş', 'hesap': 'satın alma başka bir oyuncu kimliğine ait',
                    'kullanilmis': 'satın alma doğrulanmadan önce tüketilmiş', 'baska_hesap': 'belirteç başka bir oyuncuya verilmiş'}
        n = sonuc.get('neden', '?')
        await run_in_threadpool(play.telegram, f'⚠️ Satın alma doğrulaması reddedildi: {play.urun(sku)} · neden: {nedenler.get(n, n)}'
                                + (f' · {sonuc["ayrinti"]}' if sonuc.get('ayrinti') else ''))
    return JSONResponse(sonuc)
