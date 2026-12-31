import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
import sys,json
K=sys.argv[1];A=json.load(open(K+'/ayar.json'));S=44100;D=A['bit'];n=int(D*S);rng=np.random.default_rng(8);MU=np.zeros((n+S*3,2));FX=np.zeros_like(MU);RV=np.zeros_like(MU)
fl=lambda x,f,k='low',o=2:sosfilt(butter(o,f,k,fs=S,output='sos'),x);T=lambda d:np.arange(int(d*S))/S;hz=lambda m:440*2**((m-69)/12);wn=lambda d:rng.standard_normal(int(d*S))
def ek(B,x,t,g,p=0,r=0):
    i=int(t*S);x=x[:max(0,len(B)-i)];a=np.stack([x*np.sqrt((1-p)/2),x*np.sqrt((1+p)/2)],1)*1.41*g;B[i:i+len(x)]+=a;RV[i:i+len(x)]+=a*r
def piz(m,d=.4):
    t=T(d);f=hz(m);x=sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(7+h*4))/h for h in range(1,8));return (x+fl(wn(d),[800,4000],'band')*np.exp(-t*120)*.3)*np.clip(t/.002,0,1)
def tuba(m,d=.26):
    t=T(d);x=sum(np.sin(2*np.pi*hz(m)*h*t)/h**1.2 for h in range(1,7));return np.tanh(x)*np.clip(t/.015,0,1)*np.clip((d-t)/.05,0,1)
def klar(m,d):
    t=T(d);ph=2*np.pi*hz(m)*t+.05*np.sin(2*np.pi*5.5*t);x=sum(np.sin(h*ph)*g for h,g in [(1,1),(3,.45),(5,.25),(7,.1)]);return x/1.6*np.clip(t/.02,0,1)*np.clip((d-t)/.05,0,1)
def kick():t=T(.3);return np.sin(2*np.pi*np.cumsum(48+110*np.exp(-t*40))/S)*np.exp(-t*12)
def trp():t=T(.15);return (fl(wn(.15),[1200,8000],'band')*np.exp(-t*32)+np.sin(2*np.pi*210*t)*np.exp(-t*40)*.5)
def hat():t=T(.05);return fl(wn(.05),7000,'high')*np.exp(-t*90)
def can(m,d=1.4):t=T(d);f=hz(m);return sum(np.sin(2*np.pi*f*r*t)*np.exp(-t*(3+i*2))*g for i,(r,g) in enumerate([(1,1),(2.76,.4),(5.4,.2)]))
def pop(f=600):t=T(.12);return np.sin(2*np.pi*(f*t+f*3*t*t))*np.exp(-t*30)
def vis(d,a,b):t=T(d);return fl(wn(d),[a,b],'band')*np.sin(np.pi*t/d)**2

Q=A['sorular'];SON=A['son'];b=60/124;c1=[(q['say'],q['say']+3) for q in Q];say=lambda t:any(a<=t<z for a,z in c1);say_=say
PR={0:[(45,[57,60,64]),(50,[57,62,65]),(52,[56,59,64]),(45,[57,60,64])],1:[(43,[55,58,62]),(48,[55,60,63]),(50,[54,57,62]),(43,[55,58,62])],2:[(40,[55,59,64]),(45,[57,60,64]),(47,[54,57,63]),(40,[55,59,64])]}
ME={0:[69,None,72,71,69,None,64,None,65,64,65,69,68,None,None,None,69,None,72,71,74,72,71,69,68,71,64,68,69,None,None,None],1:[74,72,70,None,67,None,70,72,75,None,74,72,72,None,None,None,74,None,69,70,72,70,69,66,67,None,70,None,67,None,None,None],2:[71,None,76,None,74,72,71,None,72,71,69,None,72,None,69,None,71,None,69,66,63,None,66,69,67,66,64,None,64,None,None,None]}
no=sum(map(ord,K))%3;prog=PR[no];mel=ME[no];t=0;k=0
while t<D-.3:
    r,ch=prog[(k//8)%4];s=say(t);g=.35 if s else 1
    if k%4==0:ek(MU,tuba(r-12 if r>47 else r),t,.2*g)
    if k%4==2:ek(MU,tuba(r-5),t,.16*g)
    if k%2==1:
        for i,m in enumerate(ch):ek(MU,piz(m,.25),t,.075*g,(i-1)*.4,.15)
    m=mel[k%32]
    if m and not s:ek(MU,klar(m,b/2*.85),t,.085,.15,.25);ek(MU,piz(m+12),t,.07,-.25,.2)
    if not s:
        if k%4==0:ek(MU,kick(),t,.42)
        if k%4==2:ek(MU,trp(),t,.2,0,.1)
        ek(MU,hat(),t,.07,.3 if k%2 else -.3)
    t+=b/2;k+=1
for a,z in c1:
    for i in range(12):
        h=np.sin(2*np.pi*(1500 if i%2 else 1100)*T(.06))*np.exp(-T(.06)*70);ek(FX,h,a+i*.25,.22,.2 if i%2 else -.2,.2)
    for i in range(3):ek(FX,kick(),a+i,.5+.12*i)
    ek(FX,fl(wn(1),[500,5000],'band')*(T(1))**2,z-1,.16)
for q in Q:
    if q.get('cvp'):
        for i,m in enumerate([76,80,83,88]):ek(FX,can(m),q['cvp']+i*.06,.17,0,.4)
        ek(FX,trp(),q['cvp'],.4,0,.3)
    for f in q['faz']:
        if f[0]>.1:ek(FX,vis(.25,900,7000),f[0]-.12,.2);ek(FX,pop(800),f[0],.2)
    if q['bas']:ek(FX,vis(.4,300,7000),q['bas']-.2,.28)
# sahne sesleri
def ton(f0,f1,d,titre=0,tf=28):t=T(d);f=f0+(f1-f0)*t/d;ph=2*np.pi*np.cumsum(f*(1+titre*np.sin(2*np.pi*tf*t)))/S;return np.sin(ph)
def mee(f=430,d=.7):t=T(d);x=np.sign(ton(f,f*.93,d,.05,9));return fl(x,[500,2200],'band',3)*np.sin(np.pi*t/d)**.6
def horoz():
    out=[]
    for f0,f1,d in[(520,760,.13),(760,700,.12),(620,900,.16),(980,620,.75)]:t=T(d);x=sum(ton(f0*h,f1*h,d,.02,34)/h for h in range(1,6));out.append(x*np.sin(np.pi*np.clip(t/d,0,1))**.5);out.append(np.zeros(int(.03*S)))
    return np.concatenate(out)
def adim():return fl(wn(.07),[250,1800],'band')*np.exp(-T(.07)*50)
def alkis(d):
    x=np.zeros(int(d*S))
    for _ in range(int(d*90)):
        i=int(rng.random()*(len(x)-S*.03));h=fl(wn(.025),[900,4500],'band')*np.exp(-T(.025)*160);x[i:i+len(h)]+=h*rng.random()
    return x*np.sin(np.pi*T(d)/d)[:len(x)]**.5
for q in Q:
    B=q['bas'];s=q['sahne'];C=q.get('cvp')
    if s=='koyun':
        for tt,f in[(.15,430),(.9,520),(2.0,390),(3.1,560),(C+.35,450),(C+.9,540)]:ek(FX,mee(f),B*0+tt if tt>4 else B+tt,.13,rng.random()*1.2-.6,.25)
        for i in range(8):
            for j in range(3):ek(FX,pop(420+60*i),B+1.95+i*.2+j*.3,.1,(-1)**i*.4)
    if s=='mus':
        for i in range(26):
            tt=B+.1+i*.21;d=.09+rng.random()*.09;x=fl(np.sign(ton(210+rng.random()*170,190+rng.random()*170,d)),[400,1700],'band')*np.sin(np.pi*T(d)/d);ek(FX,x,tt,.1,(-1)**i*.6,.2)
        ek(FX,fl(wn(.5),[4000,11000],'band')*np.sin(np.pi*T(.5)/.5)**2,B+.3,.2,.3)
    if s in('mus','aydin','agri'):
        nh={'mus':3,'aydin':5,'agri':4}[s]
        for i in range(nh):ek(FX,pop(500+90*i),q['soru']+.55+i*.12,.3,-.3+.2*i);ek(FX,trp(),C+i*.13+.3,.2)
    if s=='elma':
        for i in range(5):ek(FX,pop(300+50*i),B+.25+i*.09,.35,rng.random()-.5);ek(FX,kick(),B+.3+i*.09,.16)
        for i in range(2):ek(FX,vis(.55,500,5000),q['f2']+.2+i*.5,.35);ek(FX,pop(700+200*i),q['f2']+.2+i*.5,.35)
    if s=='horoz':
        ek(FX,horoz(),.3,.17,0,.3);ek(FX,pop(420),q['f2'],.6,0,.3);ek(FX,ton(300,900,.25)*np.exp(-T(.25)*9),q['f2']+.02,.3,0,.2);ek(FX,horoz(),C+.5,.13,0,.3)
        for i in range(9):ek(FX,can(74+(i%2)*3,.2),q['f2']+.6+i*.49,.07,(-1)**i*.5)
    if s=='aydin':
        ek(FX,ton(420,60,.6)*np.exp(-T(.6)*3),B+1.1,.4,0,.3)
        for i in range(12):ek(FX,np.sin(2*np.pi*4300*T(.05))*np.sin(np.pi*T(.05)/.05)*np.sign(np.sin(2*np.pi*38*T(.05))),B+1.7+i*.33+(i%3)*.03,.05,.5,.2)
        ek(FX,ton(200,1200,.3)*np.clip(T(.3)/.3,0,1),C-.05,.2,0,.3)
    if s=='kosu':
        t2=B
        while t2<SON:ek(FX,adim(),t2,.42,(-1)**int((t2-B)/.143)*.25,.05);t2+=.1428
        ek(FX,alkis(4.6),B+.1,.35,0,.2);ek(FX,vis(.9,500,5000),q['f2']+.2,.3)
        for i in range(4):ek(FX,pop(500+130*i),q['f2']+.9+i*.08,.22)
    if s=='terazi':
        for tt,g_ in((B+.45,.9),(q['f2']+.38,.25)):ek(FX,kick(),tt,g_);ek(FX,can(62,.9),tt,.2*g_,-.4,.3)
        ek(FX,fl(wn(.3),900)*np.exp(-T(.3)*12),q['f2']+.38,.5,.4,.2)
        for i in range(6):ek(FX,ton(900+(i%2)*120,980,.12)*np.sin(np.pi*T(.12)/.12),q['f2']+1+i*1.0,.05,(-1)**i*.5,.3)
    if s=='agri':
        for i in range(8):d=.38;x=fl(np.sign(ton(260+rng.random()*140,190,d,.03,6)),[350,1300],'band')*np.sin(np.pi*T(d)/d);ek(FX,x,B+.35+i*.68,.12,(-1)**i*.5,.25)
        for i in range(4):x=ton(660 if i%2 else 880,660 if i%2 else 880,.3)*np.sin(np.pi*T(.3)/.3)**.3;ek(FX,x,B+.05+i*.3,.05,-.5+i*.3,.4)
    if s=='anne':
        for i in range(3):ek(FX,can([76,79,83][i],.6),q['f2']+.1+i*.55,.2,-.5+.4*i,.3);ek(FX,pop(500+120*i),q['f2']+i*.55,.3)
        ek(FX,ton(300,700,.3)*np.sin(np.pi*T(.3)/.3),q['soru']+.1,.2,.5,.3)
for i in range(3):ek(FX,pop(500+130*i),SON+.2+i*.14,.4,-.3+.3*i,.2)
ek(FX,kick(),SON,.8);ek(FX,can(81),SON+.9,.2,0,.5);ek(FX,can(88),SON+1,.2,0,.5)
ir=rng.standard_normal((S,2))*np.exp(-np.arange(S)/S*6)[:,None];ir/=np.sqrt((ir**2).sum(0));WE=np.stack([fl(fftconvolve(RV[:,j],ir[:,j])[:len(RV)],300,'high') for j in(0,1)],1)*.7
m=(MU+FX+WE)[:n];m[-int(.1*S):]*=np.linspace(1,0,int(.1*S))[:,None];m=np.tanh(m);m/=abs(m).max()*1.05;sf.write(K+'/ham.wav',m,S)
