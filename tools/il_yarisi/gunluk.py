#!/usr/bin/env python3
"""Bir günün videolarını hazırlar: 12:30 ve 19:30 gözlem testleri, 15:00 ve ertesi gün 09:00 story'si.
Kullanım (kit klasöründe):  python3 gunluk.py <harfingo-medya yolu> <YYYY-AA-GG> [--tip a|b]
Aynı gün iki kez çalıştırılırsa hazır olanı atlar. Commit ve push yapmaz."""
import sys,os,json,random,subprocess as sp,datetime as dt,re,shutil
KIT=os.path.dirname(os.path.abspath(__file__));os.chdir(KIT)
M=sys.argv[1].rstrip('/');T=sys.argv[2];ZT=sys.argv[sys.argv.index('--tip')+1] if '--tip' in sys.argv else None
D=M+'/instagram/gozlem';os.makedirs(D,exist_ok=True);DF=D+'/durum.json'
durum=json.load(open(DF)) if os.path.exists(DF) else {"gozlem":[],"yaris":[]}
MG=json.load(open('metin.json'))['aciklama']  # mağaza cümlesi; iPhone yayınlanınca metin.json değişir
gun=lambda n:(dt.date.fromisoformat(T)+dt.timedelta(days=n)).isoformat()
dos=lambda t:f'{M}/instagram/gunler/{t}.txt'
def calis(*a,**k):
    r=sp.run(a,capture_output=True,text=True,**k)
    if r.returncode:sys.exit(f'HATA {a}: {r.stderr[-800:]}')
    return r.stdout
def bolumler(t):
    s=open(dos(t)).read();p=re.split(r'(?m)^(?==== )',s);return [x for x in p if x.strip()]
def yaz(t,b):open(dos(t),'w').write(''.join(x if x.endswith('\n') else x+'\n' for x in b))
def koy(t,saat,metin):
    b=bolumler(t);i=[n for n,x in enumerate(b) if x.startswith(f'=== {saat} ')]
    if i:b[i[0]]=metin
    else:b.append(metin);b.sort(key=lambda x:x[4:9])
    yaz(t,b)
if not os.path.exists(dos(T)):sys.exit(f'PLAN YOK: {dos(T)} (haftalık hazırlık henüz yapılmamış)')
# ---- gözlem testleri: öğlen ve akşam (akşamki, öğlenkinin öteki türüdür)
sa_=lambda g:g.get('saat','12:30')
tz=lambda t:next((x for x in durum.get('tuzak',[]) if x['tarih']==t),None)
def aksamcevap(t):
    # dün akşamki testin cevabını t gününün 12:30 açıklamasına ekler
    dg=(dt.date.fromisoformat(t)-dt.timedelta(days=1)).isoformat();z=tz(dg)
    d=next((g for g in durum['gozlem'] if g['tarih']==(dt.date.fromisoformat(t)-dt.timedelta(days=1)).isoformat() and sa_(g)=='19:30'),None)
    if not(d or z) or not os.path.exists(dos(t)):return
    sat=f"{z['ad']} sorusunun cevabı: {z['cevap']}" if z else f"{'dolmuş' if d['tip']=='b' else 'takip'} testinin cevabı: {d['cevap']}"
    b=bolumler(t)
    for n,x in enumerate(b):
        if x.startswith('=== 12:30 ') and 'GÖZLEM TESTİ' in x and 'Dün akşamki' not in x:
            b[n]=x.replace('\n\nKelime bulmacası',f"\n\n✅ Dün akşamki {sat}\n\nKelime bulmacası",1);yaz(t,b)
for SAAT,EK in(('12:30',''),('19:30','_aksam')):
    if EK and tz(T):continue  # o akşam hazır tuzak soru var, dokunma
    var=[g for g in durum['gozlem'] if g['tarih']==T and sa_(g)==SAAT]
    if not var:
        no=max([g['no'] for g in durum['gozlem']],default=0)+1;once=[g for g in durum['gozlem'] if (g['tarih'],sa_(g))<(T,SAAT)];son=once[-1] if once else None
        ogl=[g for g in once if sa_(g)=='12:30'];tip=(ZT if not EK else None) or ('b' if ogl and ogl[-1]['tip']=='a' else 'a');R=random.Random(no*977);kl=f'g{no}';os.makedirs(kl,exist_ok=True)
        eski=[g['cevap'] for g in durum['gozlem'][-2:] if g['tip']==tip]
        for dene in range(40):
            if tip=='a':
                sa=[g for g in once if g['tip']=='a'];tema='harf' if sa and sa[-1]['ayar'].get('tema')!='harf' else 'yuzuk'
                ay=dict(tohum=R.randrange(5,99999),tema=tema,harf=R.choice('HARFNGO'));z=min(3,len(sa)//4)
                ay['turlar']=[[3,.76,1,0],[5,.5,1,0],[4+(z>0),.4,2,0],[5+(z>1),.3-.01*z,2,1]]
            else:
                n0=n=R.randint(3,6);pl=[];K=[4,5,6,7,R.choice([4,5])]
                for uz in K:
                    p='';
                    for _ in range(uz):
                        c=R.choice('+-')
                        if n<=2:c='+'
                        if n>=9:c='-'
                        if c=='+' and p.count('+')>=5:c='-'
                        if c=='-' and p.count('-')>=4:c='+'
                        p+=c;n+=1 if c=='+' else -1
                    pl.append(p)
                if n==n0 or not 3<=n<=10 or any(p.count('+')==0 or p.count('-')==0 for p in pl):continue
                ay=dict(ilk=n0,plan=pl,adim=[.44,.38,.34,.29,.36])
            json.dump(ay,open(kl+'/ayar.json','w'));o=calis('node',f'cek{tip}.js',kl,'kareler','0.5','2000','3000')
            c=int(re.search(r'"cevap":(\d+)',o).group(1))
            if c not in eski:break
        bil=re.search(r'^\{"cevap".*$',o,re.M).group(0)
        if tip=='a':open(kl+'/bilgi.json','w').write(bil)
        calis('python3','goz/ses.py',tip,kl);calis('ffmpeg','-y','-loglevel','error','-i',kl+'/ham.wav','-af','highpass=f=35,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100',kl+'/ses.wav')
        calis('bash','goz/uret.sh',tip,kl)
        g=dict(no=no,tarih=T,saat=SAAT,tip=tip,ayar=ay,cevap=c)
        shutil.copy(kl+'/reel.mp4',f'{D}/{T}{EK}.mp4')
        if not EK:shutil.copy(kl+'/k_3000.jpg',f'{D}/{T}_story.jpg');shutil.copy(kl+'/k_2000.jpg',f'{D}/{T}_cevap.jpg')
        durum['gozlem'].append(g);durum['gozlem'].sort(key=lambda g:(g['tarih'],sa_(g)));json.dump(durum,open(DF,'w'),ensure_ascii=False,indent=1)
    else:g=var[0]
    if f'gozlem/{T}{EK}.mp4' not in open(dos(T)).read():
        ad='yüzük' if g['ayar'].get('tema')!='harf' else 'altın harf';kap='fincanda' if ad=='yüzük' else 'tasta'
        if g['tip']=='a':
            bas=['👀 GÖZLEM TESTİ · %s hangi %s?'%(ad.capitalize(),kap)][0]
            gv=[f'Gözünü {ad}ten ayırma, çünkü sonu çok hızlı 😅' if ad=='yüzük' else 'Gözünü altın harften ayırma, çünkü sonu çok hızlı 😅','Baştan sona hiç kaçırmadan takip edebildin mi? 👀','İlk izleyişte bulabilen gerçekten çok dikkatli 😏'][(g['no']+(1 if EK else 0))%3]
            ist='1, 2, 3, 4, 5... Numaranı yoruma yaz 👇'
        else:
            bas='🚐 GÖZLEM TESTİ · Dolmuşta kaç kişi var?'
            gv=['İnen bineni saydın mı? Şoförü de unutma 😏','Beş durak, sürekli inen binen var. Kaçırmadan sayabildin mi? 👀','Kafandan mı saydın, parmakla mı? 😄 Şoför de dahil!'][(g['no']+(1 if EK else 0))%3]
            ist='Bulduğun sayıyı yoruma yaz 👇'
        ek=[x for x in open(dos(T)).read().split('\n') if 'x altın' in x][:1]+[x for x in open(dos(T)).read().split('\n') if x.startswith('🎮')][:1] if EK else []
        nz="Doğru cevap yarın 12:30'daki videonun açıklamasında." if EK else "Doğru cevap yarın sabah 09:00'da story'de."
        koy(T,SAAT,f"=== {SAAT} | reel | instagram/gozlem/{T}{EK}.mp4 | alt: Gözlem testi: {'dolmuşta kaç kişi kaldığını say' if g['tip']=='b' else ad+' hangi '+kap+', takip et'}\n{bas}\n\n{gv}\n{ist}\n\n{nz} Dikkatine güvenen arkadaşına gönder, bakalım o ne diyecek!\n\nKelime bulmacası seviyorsan: Harfingo, {MG} 🇹🇷\n{''.join(x+chr(10) for x in ek)}\n#gözlemtesti #dikkattesti #zekasorusu #bulmaca #harfingo #reels\n")
        if not EK:koy(T,'15:00',f"=== 15:00 | story | instagram/gozlem/{T}_story.jpg | alt: Gözlem testi: cevabını Reels'e yorum yaz\n")
for a,b in((gun(-1),T),(T,gun(1))):
    if os.path.exists(f'{D}/{a}_cevap.jpg') and os.path.exists(dos(b)):koy(b,'09:00',f"=== 09:00 | story | instagram/gozlem/{a}_cevap.jpg | alt: Dünkü gözlem testinin cevabı\n")
aksamcevap(T);aksamcevap(gun(1))
# ---- TikTok ve YouTube Shorts metinleri: instagram/gozlem/<gün>_diger.json
def diger(t):
    cik={}
    for g in [x for x in durum['gozlem'] if x['tarih']==t]:
        oy=[x for x in durum['gozlem'] if (x['tarih'],sa_(x))<(t,sa_(g))];d=oy[-1] if oy else None;ak=sa_(g)=='19:30'
        yz=g['ayar'].get('tema')!='harf';b='Dolmuşta kaç kişi var?' if g['tip']=='b' else ('Yüzük hangi fincanda?' if yz else 'Altın harf hangi tasta?')
        dc='' if not d else f"\nÖnceki testin cevabı: {d['cevap']}"
        cik['aksam' if ak else 'gozlem']=dict(saat=sa_(g),video=f"instagram/gozlem/{t}{'_aksam' if ak else ''}.mp4",baslik=f"👀 Gözlem testi: {b} #shorts",metin=f"👀 {b} İlk izleyişte bulabildin mi?\nCevabını yoruma yaz, arkadaşına gönder 👇 Doğrusu bir sonraki testin açıklamasında!{dc}\n\nHarfingo · kelime bulmacası, {MG} 🇹🇷\n#gözlemtesti #dikkattesti #zekasorusu #bulmaca #harfingo")
    z=tz(t)
    if z:cik['aksam']=dict(saat='19:30',video=z['video'],baslik='😏 3 tuzak soru: Son soruya dikkat! #shorts',metin=f"😏 3 TUZAK SORU · Son soruya dikkat!\n\n{z['soru']}\nCevabını yoruma yaz, kendine çok güvenen arkadaşına gönder 👇\n\nHarfingo · kelime bulmacası, {MG} 🇹🇷\n#tuzaksoru #zekasorusu #bulmaca #dikkattesti #harfingo")
    json.dump(cik,open(f'{D}/{t}_diger.json','w'),ensure_ascii=False,indent=1)
diger(T)
if os.path.exists(dos(gun(1))) and any(x['tarih']==gun(1) for x in durum['gozlem']):diger(gun(1))
print(json.dumps(dict(tarih=T,gozlem=[g for g in durum['gozlem'] if g['tarih']==T]),ensure_ascii=False))
