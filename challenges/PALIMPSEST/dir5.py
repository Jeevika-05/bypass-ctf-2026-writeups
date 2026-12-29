import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
t=collections.defaultdict(collections.Counter)
t2=collections.defaultdict(collections.Counter)
for r in data:
    lg=r['lg']
    for p in range(1,len(lg)):
        (c0,d0,k0),(c1,d1,k1)=lg[p-1],lg[p]
        arr='P' if c0==par[c1] else 'C'
        t[(arr,k0,d0)][d1]+=1
        t2[(arr,k0)][d1*d0]+=1
for k,v in sorted(t.items()): print(k,dict(v))
print()
for k,v in sorted(t2.items()): print(k,dict(v))
