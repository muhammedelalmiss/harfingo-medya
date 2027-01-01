import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
S=44100;D=23.2;n=int(D*S);rng=np.random.default_rng(8);MU=np.zeros((n+S*3,2));FX=np.zeros_like(MU);RV=np.zeros_like(MU)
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

import sys
Z=dict(r1=3.2,s1=3.9,c1=6.9,r2=8.5,s2=9.2,c2=12.2,r3=13.8,s3=14.7,gel=17.55,at=18.75,vur=19.2,son=19.35)
ses=lambda t:0 if Z['c1']<=t<Z['c1']+.5 or Z['c2']<=t<Z['c2']+.5 or Z['gel']-.15<=t<Z['son']+.25 else 1
# müzik: parmak ucunda yürüyüş, giderek hızlanır
pr=[(45,[57,60,64]),(44,[56,59,64]),(50,[57,62,65]),(52,[56,59,64])];me=[69,None,68,69,None,72,71,None,69,None,65,64,None,62,64,None]
t=.02;k=0
while t<D-.25:
    bpm=112 if t<8.5 else 122 if t<13.8 else 134 if t<19 else 120;b=60/bpm;r,ch=pr[(k//8)%4];a=ses(t)
    if a:
        if k%4==0:ek(MU,tuba(r),t,.2);ek(MU,kick(),t,.3)
        if k%4==2:ek(MU,tuba(r-5),t,.15);ek(MU,trp(),t,.13,0,.1)
        if k%2:[ek(MU,piz(m,.22),t,.065,(i-1)*.4,.15) for i,m in enumerate(ch)]
        m=me[k%16]
        if m:ek(MU,piz(m,.35),t,.17,-.15,.25);ek(MU,klar(m+(12 if t>19 else 0),b/2*.7),t,.035 if t<19 else .05,.2,.25)
        ek(MU,hat(),t,.05,.3 if k%2 else -.3)
    t+=b/2;k+=1
# anne konuşması: kelimesiz klarnet "vak vak"
for i,m in enumerate([64,67,66,62,69,65,60]):
    d=.17;q=T(d);f=hz(m-5)*(1+.06*np.sin(2*np.pi*9*q));x=np.tanh(3*np.sin(2*np.pi*np.cumsum(f)/S));x=fl(x,[500+350*(i%3),1900+300*(i%2)],'band')*np.sin(np.pi*q/d);ek(FX,x,.85+i*.2,.28,0,.15)
def adim(t,g):
    q=T(.32);x=np.sin(2*np.pi*np.cumsum(42+70*np.exp(-q*35))/S)*np.exp(-q*13)+fl(wn(.32),350)*np.exp(-q*30)*1.5;ek(FX,x,t,g,0,.3)
n=0
for s in('s1','s2','s3'):
    for i in range(3):
        adim(Z[s]+i,.42+n*.05);n+=1
    for i in range(12):ek(FX,np.sin(2*np.pi*(1500 if i%2 else 1100)*T(.06))*np.exp(-T(.06)*70),Z[s]+i*.25,.13,.2 if i%2 else -.2,.15)
for z in(Z['r1'],Z['r2'],Z['r3'],2.6):ek(FX,vis(.35,500,5000),z-.1,.28)
for z in(Z['c1'],Z['c2']):
    for i,m in enumerate([76,81,85,88]):ek(FX,can(m),z+i*.06,.16,(i-1.5)*.25,.35)
    for i in range(7):ek(FX,pop(480+i*70),z+.15+i*.06,.22,(i-3)*.15)
def miyav(t,g,p):
    d=.55;q=T(d);f=520+330*np.sin(np.pi*(q/d)**.7)-90*q/d;ph=2*np.pi*np.cumsum(f)/S;x=sum(np.sin(h*ph)/h for h in range(1,7));y=fl(x,[700,1500],'band')*(q/d)*1.5+fl(x,[1500,3400],'band')*(1-q/d);ek(FX,y*np.sin(np.pi*q/d)**.6,t,g,p,.25)
miyav(5.2,.13,-.3);miyav(15.9,.24,.5)
# anne girer, terlik uçar
x=fl(wn(.3),[150,2500],'band')*np.exp(-T(.3)*18);ek(FX,x,Z['gel'],.9,.2,.3);adim(Z['gel'],.85);adim(Z['gel']+.28,.75)
for i,m in enumerate([45,48,51]):ek(FX,sum(np.tanh(2*np.sin(2*np.pi*hz(m+12*j)*T(.9)))*np.exp(-T(.9)*3) for j in(0,1)),Z['gel']+.15,.07,(i-1)*.4,.4)
q=T(.5);ek(FX,fl(wn(.5),[700,4200],'band')*(q/.5)**2*(.55+.45*np.sin(2*np.pi*22*q)),Z['vur']-.5,.8,0,.1)
x=wn(.25)*np.exp(-T(.25)*45);ek(FX,x,Z['vur'],.75,0,.5);ek(FX,kick(),Z['vur'],1)
for i in range(4):ek(FX,pop(420+i*90),Z['son']+[.3,.8,1.25,2.05][i],.3)
ir=rng.standard_normal((int(.9*S),2))*np.exp(-np.arange(int(.9*S))/S*6)[:,None];R=np.stack([fftconvolve(RV[:,i],ir[:,i])[:len(MU)] for i in(0,1)],1)*.02
O=(MU+FX+R)[:int(D*S)];O[-int(.06*S):]*=np.linspace(1,0,int(.06*S))[:,None];O=np.tanh(O*1.1);sf.write(sys.argv[1],O/abs(O).max()*.95,S)
