import itertools, numpy as np
exec(open('seedfit.py').read().split("for P in presses:\n    w=P['old']")[0])
first=[P for P in presses if P['id'].endswith('.0')]
V=np.array([P['old']+[P['pt'],P['ct']] for P in first]); rows=np.arange(len(first))
ok=np.zeros((len(first),10),bool)
for i,P in enumerate(first):
    for s in P['seeds']: ok[i,s]=True
res=[]
for nv in (1,2,3):
  for idx in itertools.combinations(range(12),nv):
    for cs in itertools.product(range(1,10),repeat=nv):
        base=(V[:,list(idx)]*np.array(cs)).sum(1)
        for e in range(10):
            sc=ok[rows,(base+e)%10].sum()
            if sc>=13: res.append((int(sc),idx,cs,e))
res.sort(reverse=True)
print(len(first)); print(res[:15])
