import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
rows=[]
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        rows.append((a,a['d']!=b['d']))
print(len(rows))
res=[]
names=list(rows[0][0]['X'].keys())
for n in names:
    for off in range(-8,9):
        for mod in (None,26,10):
            for nm,rel in (('<',lambda x,v:x<v),('>',lambda x,v:x>v)):
                ok=0
                for a,fl in rows:
                    v=a['X'][n]+off
                    if mod: v%=mod
                    ok+= (fl==rel(a['X']['new'],v))
                res.append((max(ok,len(rows)-ok),n,off,mod,nm))
res.sort(key=lambda r:-r[0])
for r in res[:12]: print(r,round(r[0]/len(rows),3))
