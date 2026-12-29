"""Yarış süresini video süresine çevirir: yarış 1.12x, bitişte ağır çekim, sonra sonuç tablosu."""
import json,sys
kl=sys.argv[1];q=json.load(open(kl+'/yaris.json'));gf=q['bit'][0][1];g=.35;G=[];vk=vt=None;f=0
while True:
    t=f/30
    if vk is None and g>=gf:vk=t
    if vk is not None and t>=vk+2.3 and vt is None:vt=t
    if vt and t>vt+5.2:break
    G.append(round(g,4))
    for _ in range(10):
        if vk is None:v=1.0 if g<1 else 1.12 if g<gf-.62 else max(.24,1.12-(g-gf+.62)*6)
        else:v=.3 if t<vk+.6 else .7
        g+=v/300
    f+=1
json.dump(dict(n=len(G),g=G,vk=vk,vt=vt),open(kl+'/zaman.json','w'));print('süre',len(G)/30)
