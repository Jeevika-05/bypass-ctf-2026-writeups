import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
ev=[]  # (c,old,d,new,flip, parent_window, etc.)
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        ev.append((key[1],a['X']['old'],a['d'],a['X']['new'],a['d']!=b['d'],a))
for cw in range(10):
    for fn,name in ((lambda e:e[3],'new'),(lambda e:e[1],'old'),(lambda e:(e[1],e[2]),'old,d')):
        t=collections.defaultdict(collections.Counter)
        for e in ev:
            if e[0]==cw: t[fn(e)][e[4]]+=1
        pure=sum(max(v.values()) for v in t.values()); tot=sum(sum(v.values()) for v in t.values())
        print(cw,name,'purity',pure,'/',tot,'classes',len(t), 'flipkeys',sorted(k for k,v in t.items() if v[True]>0 and v[False]==0)[:14])
