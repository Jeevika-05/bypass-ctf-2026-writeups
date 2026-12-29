import numpy as np
def solve(d):
    it=d['items']; B=d['budgets']; n=len(it)
    masks=np.arange(1<<n,dtype=np.int64)
    cs=[np.zeros(1<<n,dtype=np.int32) for _ in range(3)]; val=np.zeros(1<<n,dtype=np.int64)
    for i,x in enumerate(it):
        bit=((masks>>i)&1).astype(np.int32)
        for k in range(3): cs[k]+=bit*x['costs'][k]
        val+=bit*x['value']
    ok=(cs[0]<=B[0])&(cs[1]<=B[1])&(cs[2]<=B[2])
    best=val[ok].max(); ties=np.where(ok&(val==best))[0]
    cands=[sorted(it[i]['id'] for i in range(n) if (m>>i)&1) for m in ties]
    print('ties',len(cands)); sel=min(cands)
    return '%d|%s'%(best,','.join(sel))
