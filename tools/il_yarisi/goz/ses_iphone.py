import re,json,sys,os,numpy as np,soundfile as sf
KIT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(KIT+'/tuzak/ses.py').read()
bas=src[:src.index("b=60/124;")]
kl=sys.argv[1];D=15.0;TT=2.7;EK=[4.3,6.5,8.7];SN=10.9
yar=open(KIT+'/ses.py').read()
bas=bas.replace('D=35.2;n=int(D*S)',f'D={D};n=int(D*S)');exec(bas)
i=yar.index('def kes(f)');i=yar.rindex('_c={}',0,i);j=yar.index('@kes\ndef cam(');blok=yar[i:j].replace('fl(','fl(')
wn_=wn;exec(blok.replace('def tek(','def tek_('))
dv=lambda f:f()
# bekleyiş: ağır, mahzun tek ses saz; sonra neşeli majör
for i,m in enumerate([62,60,58,57]):ek(MU,saz(m),.08+i*.62,.24,0,.3)
for i in range(5):ek(FX,can(100,.12),.1+i*.5,.08,.3,.2)
ek(FX,fl(wn(.6),[500,6000],'band')*(T(.6)/.6)**2,TT-.6,.3);ek(FX,kick(),TT,1.);ek(FX,davul(),TT,.8,0,.4);ek(FX,trp(),TT+.05,.3,0,.3)
for i in range(8):ek(FX,can(84+[0,4,7,12,16,19,24,28][i],.8),TT+.1+i*.07,.13,.25*(-1)**i,.5)
st=60/126/4;t=TT+.2;k=0;AK=[[62,66,69],[67,71,74],[69,73,76],[62,66,69]];ME=[74,0,78,81,0,78,76,74,79,0,83,81,79,78,76,0,81,0,79,76,73,0,76,79,78,76,74,0,78,81,86,0]
while t<D-.5:
    q=k%16;b=(k//8)%4
    if q in(0,6,8):ek(MU,dum(),t,.42)
    if q in(4,12):ek(MU,tek_(),t,.26,.1,.15)
    if q%2==0:ek(MU,ka(),t,.1,.3 if q%4 else -.3)
    if k%4==0:ek(MU,tuba(AK[b][0]-24),t,.2)
    if k%4==2:
        for nn in AK[b]:ek(MU,saz(nn),t,.09,.25,.15)
    m=ME[k%32]
    if m:ek(MU,saz(m),t,.17,-.15,.25)
    t+=st;k+=1
for e in EK+[SN]:ek(FX,vis(.45,400,3500),e-.05,.3);ek(FX,pop(620),e+.3,.35,0,.2);ek(FX,can(88,.4),e+.34,.16,0,.4)
ek(FX,kick(),SN+.25,.9);ek(FX,trp(),SN+.5,.25,0,.3)
for i in range(6):ek(FX,can(86+[0,3,5,8,12,15][i],.8),SN+.5+i*.07,.13,.2*(-1)**i,.5)
ek(FX,pop(700),SN+1.0,.3);ek(FX,pop(860),SN+1.5,.3)
ir=rng.standard_normal((S,2))*np.exp(-np.arange(S)/S*6)[:,None];ir/=np.sqrt((ir**2).sum(0));WE=np.stack([fl(fftconvolve(RV[:,j],ir[:,j])[:len(RV)],300,'high') for j in(0,1)],1)*.7
m=(MU+FX+WE)[:n];m[-int(.1*S):]*=np.linspace(1,0,int(.1*S))[:,None];m=np.tanh(m);m/=abs(m).max()*1.05;sf.write(kl+'/ham.wav',m,S)
