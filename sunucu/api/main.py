"""Harfingo içerik servisi.

Uygulama açılışta /v1/manifest'e bakar; içerik sürümü telefondakinden yeniyse
/v1/levels.json'u indirip saklar. Sunucuya ulaşamazsa uygulamanın içindeki kopya kullanılır.
"""
import hashlib, json, os, time
from pathlib import Path
from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse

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
