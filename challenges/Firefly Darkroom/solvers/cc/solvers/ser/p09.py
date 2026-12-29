import json,random
from collections import Counter
import numpy as np
e=json.load(open('page09.json'))['evidence'][0]['json'];n=25
perms=[]
for a,b in e['label_calibration']:
    pos={v:i for i,v in enumerate(a)}
    try: perms.append(tuple(pos[v] for v in b))
    except KeyError: perms.append(None)
c=Counter(p for p in perms if p and sorted(p)==list(range(n)));print(c.most_common(3),sum(c.values()))
perm=c.most_common(1)[0][0]   # perm[j]=canonical index at exported slot j
X=np.array([t['probe'] for t in e['probe_tests']],float);Y=np.array([t['measured'] for t in e['probe_tests']],float)
Yc=np.zeros_like(Y)
for j in range(n): Yc[:,perm[j]]=Y[:,j]
random.seed(1);A=np.zeros((n,n),int)
for i in range(n):
    best=None
    for _ in range(20000):
        idx=random.sample(range(len(X)),n-1)
        cols=[j for j in range(n) if j!=i]
        Xs=X[idx][:,cols]
        sol,res,rk,_=np.linalg.lstsq(Xs,Yc[idx,i],rcond=None)
        if rk<n-1: continue
        r=np.rint(sol)
        if not np.all((r==0)|(r==1)): continue
        full=np.zeros(n);full[cols]=r
        mism=int((np.rint(X@full)!=Yc[:,i]).sum())
        if best is None or mism<best[0]: best=(mism,full)
        if mism<=e['max_corrupt_per_channel']: break
    print(i,best[0]);A[i]=best[1]
print('symmetric',(A==A.T).all(),A.trace())
edges=sorted('V%02d>V%02d'%(i,j) for i in range(n) for j in range(i+1,n) if A[i][j])
print(len(edges))
ans=','.join(edges)+'|'+','.join(map(str,perm));print(ans);open('ans/9.txt','w').write(ans)
