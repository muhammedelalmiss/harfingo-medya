#!/usr/bin/env python3
"""Bir günün videolarını hazırlar: 12:30 gözlem testi, 15:00 ve ertesi gün 09:00 story'si, 19:30 81 il yarışı.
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
# ---- gözlem testi
var=[g for g in durum['gozlem'] if g['tarih']==T]
if not var:
    no=max([g['no'] for g in durum['gozlem']],default=0)+1;son=durum['gozlem'][-1] if durum['gozlem'] else None
    tip=ZT or ('b' if son and son['tip']=='a' else 'a');R=random.Random(no*977);kl=f'g{no}';os.makedirs(kl,exist_ok=True)
    eski=[g['cevap'] for g in durum['gozlem'][-2:] if g['tip']==tip]
    for dene in range(40):
        if tip=='a':
            sa=[g for g in durum['gozlem'] if g['tip']=='a'];tema='harf' if sa and sa[-1]['ayar'].get('tema')!='harf' else 'yuzuk'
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
    g=dict(no=no,tarih=T,tip=tip,ayar=ay,cevap=c)
    shutil.copy(kl+'/reel.mp4',f'{D}/{T}.mp4');shutil.copy(kl+'/k_3000.jpg',f'{D}/{T}_story.jpg');shutil.copy(kl+'/k_2000.jpg',f'{D}/{T}_cevap.jpg');durum['gozlem'].append(g);json.dump(durum,open(DF,'w'),ensure_ascii=False,indent=1)
else:g=var[0]
if f'gozlem/{T}.mp4' not in open(dos(T)).read():
    ad='yüzük' if g['ayar'].get('tema')!='harf' else 'altın harf';kap='fincanda' if ad=='yüzük' else 'tasta'
    if g['tip']=='a':
        bas=['👀 GÖZLEM TESTİ · %s hangi %s?'%(ad.capitalize(),kap)][0]
        gv=[f'Gözünü {ad}ten ayırma, çünkü sonu çok hızlı 😅' if ad=='yüzük' else 'Gözünü altın harften ayırma, çünkü sonu çok hızlı 😅','Baştan sona hiç kaçırmadan takip edebildin mi? 👀','İlk izleyişte bulabilen gerçekten çok dikkatli 😏'][g['no']%3]
        ist='1, 2, 3, 4, 5... Numaranı yoruma yaz 👇'
    else:
        bas='🚐 GÖZLEM TESTİ · Dolmuşta kaç kişi var?'
        gv=['İnen bineni saydın mı? Şoförü de unutma 😏','Beş durak, sürekli inen binen var. Kaçırmadan sayabildin mi? 👀','Kafandan mı saydın, parmakla mı? 😄 Şoför de dahil!'][g['no']%3]
        ist='Bulduğun sayıyı yoruma yaz 👇'
    koy(T,'12:30',f"=== 12:30 | reel | instagram/gozlem/{T}.mp4 | alt: Gözlem testi: {'dolmuşta kaç kişi kaldığını say' if g['tip']=='b' else ad+' hangi '+kap+', takip et'}\n{bas}\n\n{gv}\n{ist}\n\nDoğru cevap yarın sabah 09:00'da story'de. Dikkatine güvenen arkadaşına gönder, bakalım o ne diyecek!\n\nKelime bulmacası seviyorsan: Harfingo, {MG} 🇹🇷\n\n#gözlemtesti #dikkattesti #zekasorusu #bulmaca #harfingo #reels\n")
    koy(T,'15:00',f"=== 15:00 | story | instagram/gozlem/{T}_story.jpg | alt: Gözlem testi: cevabını Reels'e yorum yaz\n")
for a,b in((gun(-1),T),(T,gun(1))):
    if os.path.exists(f'{D}/{a}_cevap.jpg') and os.path.exists(dos(b)):koy(b,'09:00',f"=== 09:00 | story | instagram/gozlem/{a}_cevap.jpg | alt: Dünkü gözlem testinin cevabı\n")
# ---- 81 il yarışı
if '81 İL YARIŞI' not in open(dos(T)).read():
    IL=json.load(open('iller.json'));no=durum['yaris'][-1]['no']+1;kl=f'y{no}';os.makedirs(kl,exist_ok=True);dun=durum['yaris'][-1]
    calis('node','fizik.mjs',kl,str(no));calis('python3','zaman.py',kl);q=json.load(open(kl+'/yaris.json'));kaz=IL[str(q['bit'][0][0]+1)][0]
    json.dump(dict(no=no,ust=f'{no}. YARIŞ: 81 İL',alt=f"Dünkü şampiyon {dun['kazanan']}. Bugün kim?" if dun['tarih']==gun(-1) else 'Senin şehrin kaçıncı olacak?',palet=(no*3)%8),open(kl+'/ayar.json','w'),ensure_ascii=False)
    calis('node','cek.js',kl,'kareler','0.5','14');calis('bash','uret.sh',kl);shutil.copy(kl+'/reel.mp4',f'{D}/{T}_yaris.mp4')
    oyun=[l for l in open(dos(T)).read().split('\n') if l.startswith('🎮')];ek=[l for l in open(dos(T)).read().split('\n') if '2x altın' in l]
    sat=f"Dünkü şampiyon {dun['kazanan']}. Bugün sıra kimde? 👀" if dun['tarih']==gun(-1) else 'Bugünün şampiyonu hangi şehir? 👀'
    koy(T,'19:30',f"=== 19:30 | reel | instagram/gozlem/{T}_yaris.mp4 | alt: 81 il plakalı toplarla yarışıyor, sonunda bütün illerin sıralaması var\n🏁 81 İL YARIŞI · {no}. YARIŞ\n\n{sat}\nPlakanı bul, şehrin kaçıncı olduysa yoruma yaz 👇 Hemşerine gönder, o da görsün!\n\n"+''.join(x+'\n' for x in ek[:1]+oyun[:1])+"\n#harfingo #81il #şehirler #plaka #yarış #memleket #reels\n")
    durum['yaris'].append(dict(no=no,tarih=T,kazanan=kaz));json.dump(durum,open(DF,'w'),ensure_ascii=False,indent=1)
# ---- TikTok ve YouTube Shorts metinleri: instagram/gozlem/<gün>_diger.json
def diger(t):
    g=next((x for x in durum['gozlem'] if x['tarih']==t),None);y=next((x for x in durum['yaris'] if x['tarih']==t),None);cik={};yol={}
    for b in bolumler(t):
        p=b.split('\n')[0].split(' | ')
        if p[1]=='reel':yol[p[0][4:9]]=p[2]
    if g:
        oy=[x for x in durum['gozlem'] if x['tarih']<t];d=oy[-1] if oy else None
        yz=g['ayar'].get('tema')!='harf';b='Dolmuşta kaç kişi var?' if g['tip']=='b' else ('Yüzük hangi fincanda?' if yz else 'Altın harf hangi tasta?')
        dc='' if not d else f"\nÖnceki testin cevabı: {d['cevap']}"
        cik['gozlem']=dict(saat='12:30',video=yol.get('12:30'),baslik=f"👀 Gözlem testi: {b} #shorts",metin=f"👀 {b} İlk izleyişte bulabildin mi?\nCevabını yoruma yaz, arkadaşına gönder 👇 Doğrusu bir sonraki testin açıklamasında!{dc}\n\nHarfingo · kelime bulmacası, {MG} 🇹🇷\n#gözlemtesti #dikkattesti #zekasorusu #bulmaca #harfingo")
    if y:cik['yaris']=dict(saat='19:30',video=yol.get('19:30'),baslik=f"🏁 81 il yarışı {y['no']}: Senin şehrin kaçıncı? #shorts",metin=f"🏁 81 il plakasıyla yarışıyor! Şehrin kaçıncı oldu? Yoruma yaz, hemşerine gönder 👇\n\nHarfingo · 81 il, kelime bulmacası, {MG} 🇹🇷\n#81il #şehirler #plaka #yarış #memleket #harfingo")
    json.dump(cik,open(f'{D}/{t}_diger.json','w'),ensure_ascii=False,indent=1)
diger(T)
print(json.dumps(dict(tarih=T,gozlem=g,yaris=[y for y in durum['yaris'] if y['tarih']==T]),ensure_ascii=False))
