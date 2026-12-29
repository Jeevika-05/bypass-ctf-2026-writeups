import itertools, numpy as np
exec(open('seedfit.py').read().split("for P in presses:\n    w=P['old']")[0])
V=np.array([P['old']+[P['pt'],P['ct']] for P in presses])  # 21x12
ok=np.zeros((len(presses),10),bool)
for i,P in enumerate(presses):
    for s in P['seeds']: ok[i,s]=True
rows=np.arange(len(presses))
res=[]
coefs=range(10)
for nv in (1,2,3):
  for idx in itertools.combinations(range(12),nv):
    for cs in itertools.product(range(1,10),repeat=nv):
        base=(V[:,list(idx)]*np.array(cs)).sum(1)
        for e in range(10):
            val=(base+e)%10
            sc=ok[rows,val].sum()
            if sc>=15: res.append((sc,idx,cs,e))
res.sort(reverse=True)
for r in res[:20]: print(r)
