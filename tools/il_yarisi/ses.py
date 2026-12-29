import sys,os;os.chdir(sys.argv[1])
import numpy as np,json,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
S=44100;Z=json.load(open('zaman.json'));J=json.load(open('yaris.json'));D=Z['n']/30;n=int(D*S);rng=np.random.default_rng(json.load(open('ayar.json'))['no']+4);vk,vt=Z['vk'],Z['vt']
MU=np.zeros((n+S*3,2));FX=np.zeros_like(MU);RV=np.zeros_like(MU)
fl=lambda x,f,k='low',o=2:sosfilt(butter(o,f,k,fs=S,output='sos'),x);T=lambda d:np.arange(int(d*S))/S;TON=[0,2,-2,3,-3,1,-1][(json.load(open('ayar.json'))['no']-1)%7];hz=lambda m:440*2**((m+TON-69)/12)
def ek(B,x,t,g,p=0,r=0):
    i=int(t*S)
    if i<0 or i>=len(B):return
    x=x[:len(B)-i];a=np.stack([x*np.sqrt((1-p)/2),x*np.sqrt((1+p)/2)],1)*1.41*g;B[i:i+len(x)]+=a;RV[i:i+len(x)]+=a*r
_c={}
def kes(f):
    def w(*a):
        k=(f.__name__,)+a
        if k not in _c:_c[k]=f(*a)
        return _c[k]
    return w
@kes
def saz(m,d=.55):
    N=int(d*S);p=S/hz(m)-.5;L=int(p);b=fl(rng.uniform(-1,1,L),6500);y=np.zeros(N+2);y[:L]=b-b.mean();fr=p-L
    for i in range(L+1,N):y[i]=.4985*(y[i-L]*(1-fr)+y[i-L-1]*fr+y[i-L-1]*(1-fr)+y[i-L-2 if i-L-2>=0 else 0]*fr) if i>=L+2 else y[i]
    y=y[:N];y+=.35*fl(y,[1800,3800],'band');return y/abs(y).max()*np.clip((d-T(d))/.05,0,1)[:N]
@kes
def dum():
    t=T(.42);return np.tanh(1.8*np.sin(2*np.pi*np.cumsum(62+95*np.exp(-t*38))/S)*np.exp(-t*9))+fl(rng.standard_normal(len(t)),2500)*np.exp(-t*90)*.25
@kes
def tek():
    t=T(.14);return fl(rng.standard_normal(len(t)),[1300,7500],'band')*np.exp(-t*42)+np.sin(2*np.pi*880*t)*np.exp(-t*55)*.45
@kes
def ka():
    t=T(.07);return fl(rng.standard_normal(len(t)),[3000,11000],'band')*np.exp(-t*85)
@kes
def davul():
    t=T(.7);return np.tanh(2.2*np.sin(2*np.pi*np.cumsum(48+70*np.exp(-t*24))/S)*np.exp(-t*5.5))+fl(rng.standard_normal(len(t)),[200,1800],'band')*np.exp(-t*30)*.5
@kes
def alkis():
    t=T(.16);return fl(rng.standard_normal(len(t)),[900,4200],'band')*(np.exp(-t*50)+.6*np.exp(-abs(t-.012)*300)+.5*np.exp(-abs(t-.024)*300))
@kes
def bas(m,d=.24):
    t=T(d);f=hz(m);return np.tanh(1.5*(np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)))*np.exp(-t*4)*np.clip((d-t)/.03,0,1)*np.clip(t/.004,0,1)
@kes
def zurna(m,d):
    t=T(d);ph=2*np.pi*np.cumsum(hz(m+.18*np.sin(2*np.pi*6*t)*np.clip(t/.15,0,1)))/S;x=sum(np.sin(h*ph)*g for h,g in enumerate([.5,.9,1,.8,.6,.45,.3,.2,.12],1));return fl(x/4,5200)*np.clip(t/.015,0,1)*np.clip((d-t)/.04,0,1)
@kes
def cam(m):
    t=T(.32);f=hz(m);return (np.sin(2*np.pi*f*t)*np.exp(-t*15)+.4*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*40)+.25*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*90))*np.clip(t/.0015,0,1)
# özgün ezgi (re hicaz)
A=[62,62,63,66,67,66,63,62,66,67,69,67,66,63,62,62];B_=[69,69,70,69,67,66,67,69,70,69,67,66,67,66,63,62];Cc=[74,72,70,69,72,70,69,67,70,69,67,66,67,66,63,62]
dv=lambda t:(60/128)
b=60/128;st=b/4;ys=vk-1.0 # ağır çekim başı
t=0;k=0
while t<ys-.02:
    bar=int(k//16);q=k%16;pr=t/ys
    ez=[A,A,B_,A,Cc,B_,A,Cc][bar%8]
    if k%2==0:
        m=ez[(k//2)%16] if bar%2==0 else ez[(k//2+8)%16]
        ek(MU,saz(m),t,.2,-.2,.18);
        if pr>.45:ek(MU,saz(m+12),t,.09,.3,.2)
        if pr>.7:ek(MU,zurna(m+12,st*2*.95),t,.045,.1,.3)
    elif rng.random()<.55:ek(MU,saz(62 if q%4==1 else 57,.3),t,.09,-.3,.1)
    if q in(0,3,8) or (q==10 and pr>.4):ek(MU,dum(),t,.42)
    if q in(6,12) or (q in(4,14) and pr>.3):ek(MU,tek(),t,.26,.15,.1)
    if q%2==1 or q==2:ek(MU,ka(),t,.1,.35 if q%4==1 else -.35)
    if q in(0,8) and pr>.18:ek(MU,davul(),t,.42)
    if q in(4,12) and pr>.3:ek(MU,alkis(),t,.2,.0,.25)
    if q%4==0 or q in(3,11):ek(MU,bas([38,38,43,38,39,43,38,39][bar%8]),t,.26)
    t+=st;k+=1
# ağır çekim: nabız + yükselme
for i,u in enumerate([0,.33,.62,.86]):ek(FX,davul(),ys+u,.75,0,.3)
tt=T(1.0);r_=fl(rng.standard_normal(len(tt)),[400,6000],'band')*(tt/1.0)**2.5;ek(FX,r_,ys,.3);f=np.cumsum(180+500*tt**2)/S;ek(FX,np.sin(2*np.pi*f)*tt**2*.6,ys,.12,0,.3)
# zafer
for q in range(int((D-vk)/st)):
    t=vk+q*st;pr=q%16;z=t>vt+.3;g=.55 if z else 1
    if pr in(0,3,8,10):ek(MU,dum(),t,.4*g)
    if pr in(4,6,12,14):ek(MU,tek(),t,.24*g,.15,.1)
    if pr in(0,8):ek(MU,davul(),t,.5*g)
    if pr in(4,12):ek(MU,alkis(),t,.24*g,0,.25)
    if q%2==0:
        m=Cc[(q//2)%16];ek(MU,saz(m),t,.2*g,-.2,.2)
        if not z:ek(MU,saz(m+12),t,.1,.3,.2);ek(MU,zurna(m+12,st*1.9),t,.07,.1,.35)
    if pr%4==0:ek(MU,bas([38,43][(q//16)%2]),t,.26*g)
tt=T(1.6);ek(FX,fl(rng.standard_normal(len(tt)),[2000,11000],'band')*np.exp(-tt*3.2),vk,.3,0,.4);ek(FX,davul(),vk,.9,0,.4)
for i in range(420):
    t=vk+.15+rng.random()**1.3*3.2;ek(FX,alkis(),t,.035*(1-min(1,(t-vk)/3.6)),rng.random()*1.6-.8,.4)
for i in range(27):ek(FX,ka(),vt+.12+i*.012*2.2,.1,rng.random()-.5)
ek(FX,cam(86),vt+.55,.22,0,.6);ek(FX,cam(93),vt+.66,.2,0,.6)
# çarpma sesleri: gerçek çarpışma anları
G=np.array(Z['g']);tv=np.arange(len(G))/30;sk=[62,63,66,67,69,70,74,75,78,79,81,82,86];son=-1;say=0;ge=0
for g,top,obj,d,x,y in J['ev']:
    if g<G[0] or g>G[-1]:continue
    t=np.interp(g,G,tv)
    if t>vt:continue
    if d<2.2 and obj<0:continue
    if t-son<.05:continue
    son=t;o=J['P'][obj] if obj>=0 else {};v=min(1,(d/9))**1.2;m=sk[int((top*5+say)%len(sk))]+(12 if obj<0 else 0);say+=1
    a=.075 if t<ys else .3
    if o.get('bump'):
        tt=T(.22);ek(FX,np.sin(2*np.pi*(300*tt+260*(1-np.exp(-tt*30))/30*3))*np.exp(-tt*14),t,.3*v+.07,x/9,.15)
    elif o.get('harf'):ek(FX,cam(m-12),t,.3*v+.09,x/9,.25)
    else:ek(FX,cam(m),t,a*1.7*v+.025,x/9,.2);
    ek(FX,ka(),t,.12*v,x/9)
tt=T(.35);ek(FX,fl(rng.standard_normal(len(tt)),[300,2500],'band')*np.exp(-tt*12),.35,.5);ek(FX,davul(),.35,.6)
ir=rng.standard_normal((int(S*1.3),2))*np.exp(-np.arange(int(S*1.3))/S*5)[:,None];ir/=np.sqrt((ir**2).sum(0));W=np.stack([fl(fftconvolve(RV[:,j],ir[:,j])[:len(RV)],300,'high') for j in(0,1)],1)*.6
m=(MU+FX+W)[:n];m[-int(.12*S):]*=np.linspace(1,0,int(.12*S))[:,None];m=np.tanh(m*1.05);m/=abs(m).max()*1.05;sf.write('ham.wav',m,S)

