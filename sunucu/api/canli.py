"""Canlı sunucu panosu: her saniye işlemci, bellek, takas, disk, ağ, istek/sn, hata, yanıt süresi,
aktif oyuncu, servisler ve derleme durumu. /v1/canli?k=ANAHTAR (sayfa) ve /v1/canli/akis (SSE).
Anahtar /var/lib/harfingo/canli-anahtar dosyasında (Telegram botu oluşturur, depoda yok)."""
import asyncio, hmac, json, os, sqlite3, subprocess, time
from pathlib import Path

ANAHTAR = Path('/var/lib/harfingo/canli-anahtar')
SAYAC = Path('/dev/shm')
SERVISLER = ('harfingo-api', 'caddy', 'harfingo-bot', 'harfingo-guvenlik', 'fail2ban')


def anahtar_dogru(k: str) -> bool:
    try:
        dogru = ANAHTAR.read_text().strip()
    except OSError:
        return False
    return bool(k) and bool(dogru) and hmac.compare_digest(k.encode(), dogru.encode())


# ---- istek sayacı (her uvicorn işçisi kendi saniyelik özetini /dev/shm'ye yazar) ----
_s = {'sn': 0, 'n': 0, 'hata': 0, 'ms': 0.0, 'maks': 0.0}


def istek_kaydet(durum: int, ms: float):
    sn = int(time.time())
    if sn != _s['sn']:
        if _s['sn']:
            try:
                (SAYAC / f'harfingo-istek-{os.getpid()}.json').write_text(json.dumps(
                    {'sn': _s['sn'], 'n': _s['n'], 'hata': _s['hata'], 'ms': _s['ms'], 'maks': _s['maks']}))
            except OSError:
                pass
        _s.update(sn=sn, n=0, hata=0, ms=0.0, maks=0.0)
    _s['n'] += 1
    _s['hata'] += durum >= 500
    _s['ms'] += ms
    _s['maks'] = max(_s['maks'], ms)


def _istekler(simdi):
    n = hata = 0; ms = maks = 0.0
    for f in SAYAC.glob('harfingo-istek-*.json'):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if d['sn'] >= simdi - 2:   # son tamamlanan saniye
            n += d['n']; hata += d['hata']; ms += d['ms']; maks = max(maks, d['maks'])
        elif d['sn'] < simdi - 3600:
            f.unlink(missing_ok=True)
    return {'istek': n, 'hata': hata, 'ort_ms': round(ms / n, 1) if n else 0, 'maks_ms': round(maks, 1)}


# ---- sistem ölçümleri ----
def _cpu():
    a = open('/proc/stat').readline().split()[1:]
    v = list(map(int, a))
    return sum(v), v[3] + v[4]


def _ag():
    rx = tx = 0
    for line in open('/proc/net/dev').readlines()[2:]:
        ad, veri = line.split(':', 1)
        if ad.strip() == 'lo':
            continue
        p = veri.split(); rx += int(p[0]); tx += int(p[8])
    return rx, tx


def _bellek():
    m = {}
    for s in open('/proc/meminfo'):
        a, _, b = s.partition(':'); m[a] = int(b.split()[0])
    top, bos = m['MemTotal'], m.get('MemAvailable', 0)
    st, sb = m.get('SwapTotal', 0), m.get('SwapFree', 0)
    return {'bellek_mb': (top - bos) // 1024, 'bellek_top_mb': top // 1024,
            'takas_mb': (st - sb) // 1024, 'takas_top_mb': st // 1024}


_yavas = {'t': 0, 'veri': {}}


def _yavas_olcumler():
    """5 saniyede bir: servisler, aktif oyuncu, derleme, disk."""
    if time.time() - _yavas['t'] < 5:
        return _yavas['veri']
    v = {}
    try:
        r = subprocess.run(['systemctl', 'is-active', *SERVISLER], capture_output=True, text=True, timeout=3)
        v['servis'] = dict(zip(SERVISLER, r.stdout.split()))
    except Exception:
        v['servis'] = {}
    try:
        c = sqlite3.connect('file:/var/lib/harfingo/oyuncu_durum.db?mode=ro', uri=True, timeout=1)
        t = time.time()
        v['oyuncu_5dk'] = c.execute('SELECT count(*) FROM durum WHERE son > ?', (t - 300,)).fetchone()[0]
        v['oyuncu_1sa'] = c.execute('SELECT count(*) FROM durum WHERE son > ?', (t - 3600,)).fetchone()[0]
        v['oyuncu_24sa'] = c.execute('SELECT count(*) FROM durum WHERE son > ?', (t - 86400,)).fetchone()[0]
        c.close()
    except sqlite3.Error:
        pass
    try:
        r = subprocess.run(['pgrep', '-u', 'ghrunner', '-f', 'Runner.Worker'], capture_output=True, timeout=2)
        v['derleme'] = r.returncode == 0
    except Exception:
        v['derleme'] = False
    st = os.statvfs('/')
    v['disk_yuzde'] = 100 - st.f_bavail * 100 // max(1, st.f_blocks)
    v['disk_bos_gb'] = round(st.f_bavail * st.f_frsize / 2**30, 1)
    _yavas.update(t=time.time(), veri=v)
    return v


async def akis():
    onceki_cpu, onceki_ag, onceki_t = _cpu(), _ag(), time.time()
    while True:
        await asyncio.sleep(1)
        t = time.time()
        top, bos = _cpu(); rx, tx = _ag(); dt = max(0.001, t - onceki_t)
        dtop, dbos = top - onceki_cpu[0], bos - onceki_cpu[1]
        veri = {'t': int(t), 'cpu': round(100 * (1 - dbos / dtop), 1) if dtop else 0.0,
                'yuk': [round(x, 2) for x in os.getloadavg()], 'cekirdek': os.cpu_count() or 1,
                'ag_in_kb': round((rx - onceki_ag[0]) / dt / 1024, 1), 'ag_out_kb': round((tx - onceki_ag[1]) / dt / 1024, 1),
                **_bellek(), **_istekler(int(t)), **_yavas_olcumler()}
        onceki_cpu, onceki_ag, onceki_t = (top, bos), (rx, tx), t
        yield f'data: {json.dumps(veri)}\n\n'


SAYFA = r'''<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Harfingo · Canlı</title>
<style>
:root{--bg:#0a1f44;--kart:#12305f;--cizgi:#1d4382;--yazi:#f8f3e6;--soluk:#9db0d3;--altin:#f2b632;--tq:#2bb3a8;--kirmizi:#ff6b6b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--yazi);font:15px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{display:flex;align-items:center;justify-content:space-between;padding:14px 16px 6px}
h1{margin:0;font-size:20px;color:var(--altin)}#nabiz{font-size:13px;color:var(--soluk)}
#nabiz b{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--tq);margin-right:6px;vertical-align:middle}
.izgara{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));gap:10px;padding:10px 16px}
.kart{background:var(--kart);border:1px solid var(--cizgi);border-radius:14px;padding:12px 12px 8px}
.ad{font-size:12px;color:var(--soluk);text-transform:uppercase;letter-spacing:.04em}
.deger{font-size:28px;font-weight:800;margin:2px 0;font-variant-numeric:tabular-nums}.deger small{font-size:13px;color:var(--soluk);font-weight:600}
canvas{width:100%;height:46px;display:block}
.uyari{color:var(--kirmizi)}.iyi{color:var(--tq)}
.satir{display:flex;flex-wrap:wrap;gap:8px;padding:2px 16px 16px}.cip{background:var(--kart);border:1px solid var(--cizgi);border-radius:20px;padding:6px 12px;font-size:13px}
.cip b{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:middle}
#derleme{display:none;margin:0 16px 6px;padding:10px 12px;border-radius:12px;background:#3b2f0b;border:1px solid var(--altin);font-size:14px}
</style></head><body>
<header><h1>Harfingo · Canlı</h1><div id="nabiz"><b></b>bağlanıyor…</div></header>
<div id="derleme">🛠 Uygulama derleniyor: işlemci ve bellekteki yükseliş bundan (geçici).</div>
<div class="izgara" id="izgara"></div>
<div class="satir" id="servis"></div>
<script>
const K=new URLSearchParams(location.search).get('k')||'';
const KARTLAR=[
 ['cpu','İşlemci','%',v=>v.cpu,100,v=>v.cpu>90],
 ['bellek','Bellek','MB',v=>v.bellek_mb,v=>v.bellek_top_mb,v=>v.bellek_mb/v.bellek_top_mb>.92,v=>' / '+v.bellek_top_mb],
 ['takas','Takas','MB',v=>v.takas_mb,v=>v.takas_top_mb,v=>v.takas_top_mb&&v.takas_mb/v.takas_top_mb>.8,v=>' / '+v.takas_top_mb],
 ['yuk','Yük (1 dk)','',v=>v.yuk[0],v=>v.cekirdek*2,v=>v.yuk[0]>v.cekirdek*2,v=>' · '+v.cekirdek+' çekirdek'],
 ['istek','İstek / sn','',v=>v.istek,null,v=>false],
 ['ms','Yanıt süresi','ms',v=>v.ort_ms,null,v=>v.ort_ms>1000,v=>' · en çok '+v.maks_ms],
 ['hata','Hata / sn','',v=>v.hata,null,v=>v.hata>0],
 ['agin','Ağ giriş','KB/s',v=>v.ag_in_kb,null,v=>false],
 ['agout','Ağ çıkış','KB/s',v=>v.ag_out_kb,null,v=>false],
 ['oyuncu','Aktif oyuncu (5 dk)','',v=>v.oyuncu_5dk??'–',null,v=>false,v=>v.oyuncu_1sa!=null?' · 1 sa '+v.oyuncu_1sa+' · 24 sa '+v.oyuncu_24sa:''],
 ['disk','Disk','%',v=>v.disk_yuzde,100,v=>v.disk_yuzde>=85,v=>v.disk_bos_gb!=null?' · '+v.disk_bos_gb+' GB boş':''],
];
const N=120, gecmis={}, iz=document.getElementById('izgara');
for(const [id,ad,birim] of KARTLAR){gecmis[id]=[];iz.insertAdjacentHTML('beforeend',
 `<div class="kart"><div class="ad">${ad}</div><div class="deger" id="d_${id}">–</div><canvas id="c_${id}"></canvas></div>`)}
function ciz(id,maks){const c=document.getElementById('c_'+id),r=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight;
 c.width=w*r;c.height=h*r;const x=c.getContext('2d');x.scale(r,r);const a=gecmis[id];if(a.length<2)return;
 const m=Math.max(maks||0,...a,1);x.beginPath();a.forEach((v,i)=>{const px=w*i/(N-1),py=h-2-(h-4)*v/m;i?x.lineTo(px,py):x.moveTo(px,py)});
 x.strokeStyle='#f2b632';x.lineWidth=2;x.stroke();x.lineTo(w*(a.length-1)/(N-1),h);x.lineTo(0,h);x.closePath();x.fillStyle='rgba(242,182,50,.12)';x.fill()}
let son=0;
function bagla(){const es=new EventSource('/v1/canli/akis?k='+encodeURIComponent(K));
 es.onmessage=e=>{const v=JSON.parse(e.data);son=Date.now();
  for(const [id,ad,birim,f,maks,uyari,ek] of KARTLAR){const d=f(v),el=document.getElementById('d_'+id);
   el.innerHTML=(typeof d==='number'?d.toLocaleString('tr-TR'):d)+' <small>'+birim+(ek?ek(v):'')+'</small>';
   el.className='deger'+(uyari(v)?' uyari':'');if(typeof d==='number'){gecmis[id].push(d);if(gecmis[id].length>N)gecmis[id].shift()}
   ciz(id,typeof maks==='function'?maks(v):maks)}
  document.getElementById('derleme').style.display=v.derleme?'block':'none';
  document.getElementById('servis').innerHTML=Object.entries(v.servis||{}).map(([a,s])=>
   `<span class="cip"><b style="background:${s==='active'?'#2bb3a8':'#ff6b6b'}"></b>${a}: ${s==='active'?'çalışıyor':s}</span>`).join('')};
 es.onerror=()=>{es.close();setTimeout(bagla,3000)}}
setInterval(()=>{const n=document.getElementById('nabiz'),ok=Date.now()-son<3000;
 n.innerHTML=`<b style="background:${ok?'#2bb3a8':'#ff6b6b'}"></b>`+(ok?'canlı · '+new Date().toLocaleTimeString('tr-TR'):'bağlantı bekleniyor…')},500);
bagla();
</script></body></html>'''
