import re,json,sys,os,numpy as np,soundfile as sf
KIT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(KIT+'/tuzak/ses.py').read()
bas=src[:src.index("b=60/124;")]
kl=sys.argv[1];D=20.0;EK=[9.0,13.6];SN=16.0;BIT=7.9
yar=open(KIT+'/ses.py').read()
bas=bas.replace('D=35.2;n=int(D*S)',f'D={D};n=int(D*S)');exec(bas)
i=yar.index('def kes(f)');i=yar.rindex('_c={}',0,i);j=yar.index('@kes\ndef cam(');blok=yar[i:j].replace('fl(','fl(')
wn_=wn;exec(blok.replace('def tek(','def tek_('))
import soundfile as _s
def oku(n):
    x,r=_s.read(kl+'/sfx/'+n+'.wav');x=x if x.ndim==1 else x.mean(1)
    if r!=S:x=np.interp(np.arange(int(len(x)*S/r))*r/S,np.arange(len(x)),x)
    return x/max(1e-6,abs(x).max())
KE=[(2.1,3.5,5),(4.0,4.95,4),(5.35,6.2,4),(6.55,7.45,5)]
for a,b,nh in KE:
    for i in range(nh):ek(FX,oku('tap%d'%i),a+(b-a)*(i-.15 if i else 0)/(nh-1),.34,-.15+.08*i,.1)
    ek(FX,oku('word'),b+.05,.5,0,.25)
    for i in range(nh):ek(FX,pop(520+70*i),b+.12+i*.07,.2)
ek(FX,oku('win'),BIT-.05,.6,0,.25);ek(FX,kick(),BIT,.7);ek(FX,trp(),BIT+.05,.25,0,.3)
ek(FX,vis(.35,900,7000),0,.2);ek(FX,kick(),0,.6)
for i in range(14):ek(FX,pop(420+45*i),9.7+i*.14,.16,(-1)**i*.3)
for t0 in (10.2,10.7,11.1,11.5):ek(FX,vis(.25,700,5000),t0-.1,.16);ek(FX,trp(),t0,.18)
ek(FX,oku('win'),11.6,.55,0,.25);ek(FX,kick(),11.65,.9)
st=60/122/4;t=0;k=0;AK=[[62,66,69],[67,71,74],[69,73,76],[62,66,69]];ME=[74,0,78,81,0,78,76,74,79,0,83,81,79,78,76,0,81,0,79,76,73,0,76,79,78,76,74,0,78,81,86,0]
while t<D-.5:
    q=k%16;b=(k//8)%4;yv=.55 if t<BIT-.2 else 1
    if q in(0,6,8):ek(MU,dum(),t,.42*yv)
    if q in(4,12):ek(MU,tek_(),t,.26*yv,.1,.15)
    if q%2==0:ek(MU,ka(),t,.1,.3 if q%4 else -.3)
    if k%4==0:ek(MU,tuba(AK[b][0]-24),t,.2*yv)
    if k%4==2:
        for nn in AK[b]:ek(MU,saz(nn),t,.08*yv,.25,.15)
    m=ME[k%32]
    if m and t>BIT:ek(MU,saz(m),t,.17,-.15,.25)
    t+=st;k+=1
for e in EK+[SN]:ek(FX,vis(.45,400,3500),e-.05,.32);ek(FX,pop(620),e+.3,.3,0,.2);ek(FX,can(88,.4),e+.34,.13,0,.4)
ek(FX,kick(),SN+.25,.9);ek(FX,trp(),SN+.5,.25,0,.3)
for i in range(8):ek(FX,pop(480+70*i),SN+.1+i*.04,.2,-.35+.1*i)
for i in range(6):ek(FX,can(86+[0,4,7,12,16,19][i],.8),SN+.5+i*.07,.13,.2*(-1)**i,.5)
ek(FX,pop(700),SN+1,.3);ek(FX,pop(860),SN+1.5,.3)
ir=rng.standard_normal((S,2))*np.exp(-np.arange(S)/S*6)[:,None];ir/=np.sqrt((ir**2).sum(0));WE=np.stack([fl(fftconvolve(RV[:,j],ir[:,j])[:len(RV)],300,'high') for j in(0,1)],1)*.7
m=(MU+FX+WE)[:n];m[-int(.1*S):]*=np.linspace(1,0,int(.1*S))[:,None];m=np.tanh(m);m/=abs(m).max()*1.05;sf.write(kl+'/ham.wav',m,S)
