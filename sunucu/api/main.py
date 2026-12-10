"""Harfingo içerik servisi.

Uygulama açılışta /v1/manifest'e bakar; içerik sürümü telefondakinden yeniyse
/v1/levels.json'u indirip saklar. Sunucuya ulaşamazsa uygulamanın içindeki kopya kullanılır.
"""
import hashlib, json, os, time
from collections import deque
from pathlib import Path
from fastapi import BackgroundTasks, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse

import play

ROOT = Path(os.environ.get('HARFINGO_ICERIK', Path(__file__).resolve().parent.parent / 'icerik'))
app = FastAPI(title='Harfingo', docs_url=None, redoc_url=None, openapi_url=None)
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


@app.get('/admin/', response_class=HTMLResponse)
def admin():
    lv = load('levels.json')['doc']
    n = sum(len(t) for tiers in lv['levelTiers'].values() for t in tiers)
    rows = ''.join(f"<tr><td>{plate}</td><td>{sum(len(t) for t in tiers)}</td></tr>" for plate, tiers in sorted(lv['levelTiers'].items(), key=lambda x: int(x[0])))
    return f"""<!doctype html><meta charset=utf-8><title>Harfingo yönetim</title>
<style>body{{font-family:system-ui;margin:2rem;max-width:720px}}td,th{{padding:4px 12px;border-bottom:1px solid #ddd}}</style>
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
    return JSONResponse(sonuc)
