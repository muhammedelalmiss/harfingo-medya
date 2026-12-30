import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
S=44100;D=35.2;n=int(D*S);rng=np.random.default_rng(8);MU=np.zeros((n+S*3,2));FX=np.zeros_like(MU);RV=np.zeros_like(MU)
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
b=60/124;c1=[(6.6,9.6),(14.9,17.9),(28.2,31.2)];say=lambda t:any(a<=t<z for a,z in c1)
prog=[(45,[57,60,64]),(50,[57,62,65]),(52,[56,59,64]),(45,[57,60,64])];mel=[69,None,72,71,69,None,64,None,65,64,65,69,68,None,None,None,69,None,72,71,74,72,71,69,68,71,64,68,69,None,None,None]
t=0;k=0
while t<D-.3:
    r,ch=prog[(k//8)%4];s=say(t);g=.35 if s else 1
    if k%4==0:ek(MU,tuba(r-12 if r>47 else r),t,.2*g)
    if k%4==2:ek(MU,tuba(r-5),t,.16*g)
    if k%2==1:
        for i,m in enumerate(ch):ek(MU,piz(m,.25),t,.075*g,(i-1)*.4,.15)
    m=mel[k%32]
    if m and not s:ek(MU,klar(m if t<20.3 else m-0,b/2*.85),t,.085,.15,.25);ek(MU,piz(m+12),t,.07,-.25,.2)
    if not s:
        if k%4==0:ek(MU,kick(),t,.42)
        if k%4==2:ek(MU,trp(),t,.2,0,.1)
        ek(MU,hat(),t,.07,.3 if k%2 else -.3)
    t+=b/2;k+=1
for a,z in c1:
    for i in range(12):
        q=a+i*.25;h=np.sin(2*np.pi*(1500 if i%2 else 1100)*T(.06))*np.exp(-T(.06)*70);ek(FX,h,q,.22,.2 if i%2 else -.2,.2)
    for i in range(3):ek(FX,kick(),a+i,.5+.12*i)
    ek(FX,fl(wn(1),[500,5000],'band')*(T(1))**2,z-1,.16)
for z in(9.6,17.9):
    for i,m in enumerate([76,80,83,88]):ek(FX,can(m),z+i*.06,.17,0,.4)
    ek(FX,trp(),z,.4,0,.3)
# dolmuş
t=T(4.6);mot=np.tanh(3*np.sin(2*np.pi*np.cumsum(38+4*np.sin(t*2))/S))*(1-np.clip((t-.9)/.6,0,.7));ek(FX,fl(mot,260),0,.12)
def korna(d):t=T(d);return fl(np.sign(np.sin(2*np.pi*392*t))+np.sign(np.sin(2*np.pi*494*t)),2600)*np.clip(t/.01,0,1)*np.clip((d-t)/.03,0,1)*.4
ek(FX,korna(.12),.05,.28,0,.2);ek(FX,korna(.24),.22,.28,0,.2);ek(FX,vis(.5,1500,5000),1.05,.1)
for i in range(3):ek(FX,pop(700-i*80),1.7+i*.32,.35,.2*i-.2);ek(FX,trp(),2.22+i*.32,.12)
for i in range(5):ek(FX,pop(420+i*90),3.1+i*.24,.32,.2*i-.4)
ek(FX,korna(.1),4.6,.25);ek(FX,korna(.1),4.75,.25)
t=T(7);ek(FX,fl(np.tanh(3*np.sin(2*np.pi*np.cumsum(30+18*np.clip(t,0,1))/S)),260),4.7,.08)
# asker
for k in range(int(5.9*5.2/np.pi)):
    q=12.0+k*np.pi/5.2;x=fl(wn(.09),[250,1800],'band')*np.exp(-T(.09)*45);ek(FX,x,q,.35,(-1)**k*.2,.15)
for i in range(4):ek(FX,pop(500+90*i),13.4+i*.12,.3,-.3+.2*i);ek(FX,trp(),17.9+i*.13+.3,.2)
for i in range(10):t=T(.5);ek(FX,fl(np.sign(np.sin(2*np.pi*(190+rng.random()*150)*t*(1+.12*t))),[500,1500],'band')*np.sin(np.pi*t/.5)*.5,18+rng.random()*.35,.05,rng.random()*1.6-.8,.4)
# çay
for i in range(10):x=can(93+[0,3,5,7,10][i%5],.35);ek(FX,x,20.42+i*.05,.09,rng.random()-.5,.3)
for i in range(3):
    q=22.35+i*.42;t=T(.42);x=fl(wn(.42),[700,3200],'band')*(.55+.45*np.sin(2*np.pi*23*t))*np.sin(np.pi*t/.42);ek(FX,x,q,.34,.2*i-.2,.1);ek(FX,can(96,.3),q+.58,.14,0,.3)
for i in range(2):
    q=24.4+i*.55;ek(FX,can(98,.5),q+.38,.3,-.3+.6*i,.3);ek(FX,can(91,.4),q+.43,.2,-.3+.6*i,.3);t=T(.7);ek(FX,fl(wn(.7),[500,4200],'band')*np.exp(-t*6)*np.clip(t/.03,0,1),q+.4,.32,-.3+.6*i,.2)
for q in(4.7,12.5,20.45,26.2):ek(FX,vis(.25,900,7000),q-.12,.2);ek(FX,pop(800),q,.2)
for q in(12,20.3):ek(FX,vis(.4,300,7000),q-.2,.28)
for i in range(3):ek(FX,pop(500+130*i),31.4+i*.14,.4,-.3+.3*i,.2)
ek(FX,kick(),31.2,.8);ek(FX,can(81),32.1,.2,0,.5);ek(FX,can(88),32.2,.2,0,.5)
ir=rng.standard_normal((S,2))*np.exp(-np.arange(S)/S*6)[:,None];ir/=np.sqrt((ir**2).sum(0));WE=np.stack([fl(fftconvolve(RV[:,j],ir[:,j])[:len(RV)],300,'high') for j in(0,1)],1)*.7
m=(MU+FX+WE)[:n];m[-int(.1*S):]*=np.linspace(1,0,int(.1*S))[:,None];m=np.tanh(m);m/=abs(m).max()*1.05;sf.write('ham.wav',m,S)
print([ (a,round(20*np.log10(MU[a*S:(a+4)*S].std()),1),round(20*np.log10(FX[a*S:(a+4)*S].std()),1)) for a in range(0,34,4)])
