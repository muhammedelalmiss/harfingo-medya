import re,json,sys,os,numpy as np,soundfile as sf
KIT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(KIT+'/tuzak/ses.py').read()
bas=src[:src.index("b=60/124;")]
tip=sys.argv[1];kl=sys.argv[2]
yar=open(KIT+'/ses.py').read()
if tip=='a':
    q=json.load(open(kl+'/bilgi.json'));D=round(q['sure']*30)/30;BIT=q['bitis'];T0=2.75
else:
    a=json.load(open(kl+'/ayar.json'));t0=2.95;DU=[]
    for p,ad in zip(a['plan'],a['adim']):
        v=t0+.85;q=v+.12;ev=[]
        for c in p:ev.append((q,1 if c=='+' else -1));q+=ad
        DU.append((t0,v,ev));t0=q+.42
    BIT=t0+.75;D=round((BIT+5.2)*30)/30;T0=2.6
bas=bas.replace('D=35.2;n=int(D*S)',f'D={D};n=int(D*S)');exec(bas)
i=yar.index('def kes(f)');i=yar.rindex('_c={}',0,i);j=yar.index('@kes\ndef cam(');blok=yar[i:j].replace('fl(','fl(')
wn_=wn;exec(blok.replace('def tek(','def tek_('))
dv=lambda f:f()
# --- müzik: gittikçe hızlanan darbuka + saz (hicaz)
mel=[62,62,63,66,67,66,63,62,66,67,69,67,66,63,62,62];mel2=[74,72,70,69,72,70,69,67,70,69,67,66,67,66,63,62]
t=0.;k=0
def bpm(t):
    if t<T0:return 104
    return 104+44*min(1,(t-T0)/(BIT-T0))
while t<D-.1:
    st=60/bpm(min(t,BIT-.01))/4;q=k%16;son=t>=BIT
    if t<BIT-.05 or t>BIT+.95:
        g=.5 if son or t<T0 else 1
        if q in(0,3,8,10):ek(MU,dum(),t,.4*g)
        if q in(4,6,12,14):ek(MU,tek_(),t,.22*g,.15,.1)
        if q%2:ek(MU,ka(),t,.09*g,.3 if q%4==1 else -.3)
        if q in(0,8):ek(MU,tuba(38 if (k//16)%2==0 else 43),t,.2*g)
        if k%2==0:
            m=(mel if (k//32)%2==0 else mel2)[(k//2)%16];ek(MU,saz(m),t,.17*g,-.2,.2)
            if t>T0+(BIT-T0)*.55 and not son:ek(MU,saz(m+12),t,.08,.3,.2)
    t+=st;k+=1
if tip=='a':
    for i in range(7):ek(FX,can(93+[0,3,7,10,12,15,19][i],.9),.1+i*.13,.1,.2*(-1)**i,.6)
    ek(FX,vis(.45,300,2500),1.5,.22);ek(FX,can(88,.4),1.96,.3,0,.3);ek(FX,kick(),1.96,.7);ek(FX,can(91,.3),2.16,.12)
    for (h,d,c) in q_ if False else q['hamle'] if False else json.load(open(kl+'/bilgi.json'))['hamle']:
        for z in range(c):
            tt=T(d);x=fl(wn(d),[700,3800],'band')*np.sin(np.pi*tt/d)**1.3*(1+.4*np.sin(2*np.pi*31*tt));ek(FX,x[:len(tt)],h,.22,(-1)**z*.35,.1)
        ek(FX,can(95+int(rng.integers(0,4)),.22),h+d*.96,.13,rng.random()-.5,.2)
    son=[BIT+.35+n*.13 for n in range(5)]
else:
    kor=lambda d:fl(np.sign(np.sin(2*np.pi*392*T(d)))+np.sign(np.sin(2*np.pi*494*T(d))),2600)*np.clip(T(d)/.01,0,1)*np.clip((d-T(d))/.03,0,1)*.4
    ek(FX,kor(.12),.05,.26,0,.2);ek(FX,kor(.22),.22,.26,0,.2)
    for i in range(6):ek(FX,vis(.12,500,3000),2.15+i*.07,.2,-.5+i*.2)
    ni=no=0
    for (a0,v,ev) in DU:
        x=np.tanh(3*np.sin(2*np.pi*np.cumsum(38+40*np.sin(np.pi*T(.85)/.85))/S))*np.sin(np.pi*T(.85)/.85);ek(FX,fl(x,300),a0,.2);ek(FX,vis(.22,1800,6000),v-.12,.13)
        ek(FX,vis(.16,400,2500),v,.22);ek(FX,trp(),ev[-1][0]+.62,.2)
        for (e,y) in ev:
            if y>0:ek(FX,pop(420),e,.42,.35,.1);ek(FX,trp(),e+.38,.12,.1)
            else:ek(FX,pop(820)[::-1],e,.36,-.35,.1);ek(FX,kick(),e+.38,.25,-.3)
    ek(FX,kor(.1),t0,.25);ek(FX,kor(.1),t0+.15,.25)
    son=[]
# bitiş
ek(FX,fl(wn(.8),[500,6000],'band')*(T(.8)/.8)**2,BIT-.8,.25);ek(FX,kick(),BIT,1.0);ek(FX,davul(),BIT,.8,0,.4)
for s_ in son:ek(FX,pop(520+90*son.index(s_)),s_,.4,0,.2)
ek(FX,can(81),BIT+1.2,.2,0,.5);ek(FX,can(88),BIT+1.32,.2,0,.5)
ir=rng.standard_normal((S,2))*np.exp(-np.arange(S)/S*6)[:,None];ir/=np.sqrt((ir**2).sum(0));WE=np.stack([fl(fftconvolve(RV[:,j],ir[:,j])[:len(RV)],300,'high') for j in(0,1)],1)*.7
m=(MU+FX+WE)[:n];m[-int(.1*S):]*=np.linspace(1,0,int(.1*S))[:,None];m=np.tanh(m);m/=abs(m).max()*1.05;sf.write(kl+'/ham.wav',m,S)
print(tip,D,[(a,round(20*np.log10(MU[a*S:(a+3)*S].std()+1e-9),1),round(20*np.log10(FX[a*S:(a+3)*S].std()+1e-9),1)) for a in range(0,int(D)-2,3)])
