import R from '@dimforge/rapier2d-compat';import fs from 'fs';await R.init();
const RY=.46,HZ=120;const W=5.7;
export function kur(seed,kisa){let s=seed*7919+13;const rnd=()=>{s=(s*48271)%2147483647;return s/2147483647};for(let i=0;i<20;i++)rnd();
 const w=new R.World({x:0,y:-9.81*1.15});w.timestep=1/HZ;const P=[];// parçalar
 const sab=(tip,x,y,a,o)=>{const kin=o.kin;const b=w.createRigidBody((kin?R.RigidBodyDesc.kinematicPositionBased():R.RigidBodyDesc.fixed()).setTranslation(x,y).setRotation(a||0));let c=[];
  if(tip=='kutu')c=[R.ColliderDesc.roundCuboid(o.w/2-.06,o.h/2-.06,.06)];if(tip=='top')c=[R.ColliderDesc.ball(o.r)];
  if(tip=='pervane'){for(let k=0;k<o.kol;k++)c.push(R.ColliderDesc.roundCuboid(o.r-.08,.1,.08).setRotation(k*Math.PI/o.kol));c.push(R.ColliderDesc.ball(.42))}
  if(tip=='cark'){for(let k=0;k<8;k++){const q=k*Math.PI/4;c.push(R.ColliderDesc.roundCuboid(.5,.5,.12).setTranslation(Math.cos(q)*o.r,Math.sin(q)*o.r).setRotation(q))}c.push(R.ColliderDesc.ball(o.r-.35))}
  const ix=P.length;P.push({tip,x,y,a:a||0,...o,b});c.forEach(q=>{q.setRestitution(o.e??.35).setFriction(o.f??.25);const h=w.createCollider(q,b);H.set(h.handle,ix)});return ix};
 const H=new Map();const kutu=(x,y,w,h,a,o={})=>sab('kutu',x,y,a,{w,h,...o});
 let y=0;const SON=-116;
 // duvar
 kutu(-W-.3,(14+SON-14)/2,.6,14-SON+14,0,{duvar:1,e:.3});kutu(W+.3,(14+SON-14)/2,.6,14-SON+14,0,{duvar:1,e:.3});
 const kapi=[kutu(-W/2,.0,W+.02,.35,0,{kapi:-1,kin:1,renk:1}),kutu(W/2,.0,W+.02,.35,0,{kapi:1,kin:1,renk:1})];
 // Bölümler: ilk çiviler ve son düzlük sabit, aradaki altı bölümün sırası ve yönü yarış numarasına göre karışır
 y=-5;for(let r=0;r<5;r++)for(let i=0;i<6-(r%2);i++){const x=(i-(5-(r%2))/2)*2.05;if(Math.abs(x)<W-.2)sab('top',x,y-r*1.9,0,{r:.24,e:.55,civi:1})}
 const ay=seed==1?1:rnd()<.5?-1:1;const BOL={
 harf:[12,y=>[['H','A','R','F'],['İ','N','G','O']].forEach((L,k)=>L.forEach((h,i)=>kutu((i-1.5)*(k?2.62:2.86),y-k*4.4,1.55,1.55,0,{harf:h,e:.5,f:.03,kin:1,sal:[.32,2.3,i*1.3+k]}))),0],
 pervane:[14,y=>[[-2.9,0,1],[2.9,0,-1],[0,-4.3,1],[-3,-8.4,-1],[3,-8.4,1]].forEach(([x,q,d])=>sab('pervane',ay*x,y+q,0,{r:x==0?2.2:2.05,kol:2,kin:1,hiz:ay*d*2.6,e:.3})),1.5],
 cark:[15,y=>{kutu(-4.2,y,3.6,.4,-.7,{renk:2,f:.05});kutu(4.2,y,3.6,.4,.7,{renk:2,f:.05});sab('cark',0,y-6.6,0,{r:2.45,kin:1,hiz:ay*2.1,harfler:'HARFİNGO',e:.4})},0],
 zikzak:[12.5,y=>{for(let i=0;i<3;i++){const d=(i%2?1:-1)*ay;kutu(d*1.9,y-i*3.6,7.8,.4,d*.36,{renk:3,f:.03,e:.2})}},.5],
 zipzip:[13,y=>[[-3.3,0],[3.3,0],[0,-2.9],[-3.6,-5.9],[3.6,-5.9],[0,-8.8]].forEach(([x,q])=>sab('top',x,y+q,0,{r:1.12,e:1.15,bump:1})),1],
 kayan:[10.5,y=>{for(let i=0;i<3;i++)kutu(0,y-i*3.2,3.3,.6,0,{kin:1,kay:[2.3*ay,1.5+i*.23,i*1.7],renk:4,e:.5})},1]};
 const ad=Object.keys(BOL);if(seed!=1)for(let i=ad.length-1;i>0;i--){const j=Math.floor(rnd()*(i+1));[ad[i],ad[j]]=[ad[j],ad[i]]}
 y=-17;ad.forEach(a=>{y-=BOL[a][2];BOL[a][1](y);y-=BOL[a][0]});
 // 10 son düzlük: çivi + zikzak
 y=-93.5;for(let r=0;r<3;r++)for(let i=0;i<6-(r%2);i++){const x=(i-(5-(r%2))/2)*2.05;if(Math.abs(x)<W-.2)sab('top',x,y-r*1.75,0,{r:.24,e:.6,civi:1})}
 y=-102;[[-2.75,0],[2.75,0]].forEach(([x,q],i)=>sab('pervane',x,y+q,i,{r:1.75,kol:2,kin:1,hiz:i%2?-2.4:2.4,e:.4}));
 const BIT=-108;kutu(0,SON-8,14,.6,0,{taban:1});
 // toplar
 const B=[],sira=[...Array(81).keys()];for(let i=80;i>0;i--){const j=Math.floor(rnd()*(i+1));[sira[i],sira[j]]=[sira[j],sira[i]]}
 sira.forEach((id,k)=>{const r=Math.floor(k/11),c=k%11;const b=w.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation((c-5)*1.0+(r%2?.12:-.12)+(rnd()-.5)*.05,.75+r*.96).setCcdEnabled(true).setLinearDamping(.05).setAngularDamping(.2));const h=w.createCollider(R.ColliderDesc.ball(RY).setRestitution(.42).setFriction(.2).setDensity(1).setActiveEvents(R.ActiveEvents.COLLISION_EVENTS),b);B[id]=b;H.set(h.handle,-1-id)});
 const eq=new R.EventQueue(true);const yol=[],ev=[],bit=[],lider=[],son=new Array(81).fill(0),dur=B.map(()=>[0,0]);let kapa=.7;const N=HZ*75;let f=0;
 for(;f<N;f++){const t=f/HZ;
  P.forEach(p=>{if(p.hiz)p.b.setNextKinematicRotation(p.a+p.hiz*t);if(p.sal)p.b.setNextKinematicRotation(p.sal[0]*Math.sin(t*p.sal[1]+p.sal[2]));if(p.kay)p.b.setNextKinematicTranslation({x:p.kay[0]*Math.sin(t*p.kay[1]+p.kay[2]),y:p.y});if(p.kapi){const u=Math.min(1,Math.max(0,(t-kapa)/.22));p.b.setNextKinematicTranslation({x:p.x+p.kapi*u*(W+.6),y:p.y})}});
  const v0=B.map(b=>b.linvel());w.step(eq);eq.drainCollisionEvents((a,b,st)=>{if(!st)return;const i=H.get(a),j=H.get(b);const top=i<0?-1-i:-1-j,obj=i<0?j:i;const v1=B[top].linvel(),d=Math.hypot(v1.x-v0[top].x,v1.y-v0[top].y);if(d>1.2){const q=B[top].translation();ev.push([+(f/HZ).toFixed(3),top,obj,+d.toFixed(2),+q.x.toFixed(2),+q.y.toFixed(2)])}});
  let en=0,e=1e9;const kare=new Array(81*2);B.forEach((b,i)=>{const p=b.translation();kare[i*2]=p.x;kare[i*2+1]=p.y;if(p.y<BIT&&!son[i]){son[i]=1;bit.push([i,t])}if(p.y<e){e=p.y;en=i}
   if(f%60==0){if(Math.hypot(p.x-dur[i][0],p.y-dur[i][1])<.35&&p.y>BIT&&t>2)b.applyImpulse({x:(rnd()-.5)*3.2,y:1.6},true);dur[i]=[p.x,p.y]}});
  if(!bit.length&&(f%12==0))lider.push(en);if(f%2==0)yol.push(kare);if(bit.length==81)break}
 return {P:P.map(({b,...q})=>q),yol,ev,bit,lider,BIT,f}}
// node fizik.mjs <klasör> <yarış no> : numaraya bağlı ilk tohumdan başlar, çekişmeli (liderliği çok değişen, bitişi yakın) ilk yarışı yazar.
// Kazanan ile ilgili hiçbir seçim yapılmaz.
const [,,kl,no]=process.argv;let sd=+no*1000,r;for(;;sd++){r=kur(sd);const b=r.bit;if(b.length<81)continue;const t1=b[0][1],ara=b[1][1]-t1,fark=new Set(r.lider).size;console.log(sd,'kazanan',b[0][0]+1,'t',t1.toFixed(1),'ara',ara.toFixed(3),'lider',fark);if(t1>23&&t1<31.5&&ara>.004&&ara<.3&&fark>=8)break}
fs.writeFileSync(kl+'/yol.bin',Buffer.from(new Float32Array(r.yol.flat()).buffer));const {yol,...q}=r;q.n=yol.length;q.tohum=sd;fs.writeFileSync(kl+'/yaris.json',JSON.stringify(q));
