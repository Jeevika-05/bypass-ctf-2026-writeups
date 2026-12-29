import pickle, collections, itertools
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
rows=[]
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        rows.append((a,b['d']))
print(len(rows),collections.Counter(d for a,d in rows))
X=lambda a:a['X']
cands={}
for n in ['pt','ct','seed','q','c','pos','i','wq','pw','c0','c1']+[f'w{j}' for j in range(10)]:
    cands[n]=lambda a,n=n:X(a)[n]
for n,f in cands.items():
    for off in range(0,26):
        for nm,rel in (('new<',lambda a,v:X(a)['new']<v),('new>',lambda a,v:X(a)['new']>v)):
            pass
res=[]
for n,f in cands.items():
    for mod in (26,10,13):
      for a_ in (1,):
        for off in range(mod):
            for nm,rel in (('<',lambda x,v:x<v),('>',lambda x,v:x>v)):
                ok=sum(1 for a,d in rows if (d==1)==rel(X(a)['new'],(f(a)+off)%mod))
                res.append((max(ok,len(rows)-ok),n,mod,off,nm))
res.sort(reverse=True)
for r in res[:10]: print(r, round(r[0]/len(rows),3))
# also constant thresholds per wheel
for cw in range(10):
    sub=[(X(a)['new'],d) for a,d in rows if X(a)['c']==cw]
    best=max(((sum(1 for n,d in sub if (n>=t)==(d==-1)),t,'ge->minus') for t in range(27)),default=None)
    best2=max(((sum(1 for n,d in sub if (n>=t)==(d==1)),t,'ge->plus') for t in range(27)),default=None)
    print(cw,len(sub),max(best,best2))
