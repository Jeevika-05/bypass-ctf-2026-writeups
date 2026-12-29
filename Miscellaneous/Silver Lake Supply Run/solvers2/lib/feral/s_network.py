import random, numpy as np
from collections import Counter
def solve(d):
    nodes=d['nodes']; n=len(nodes)
    # export permutation from label calibration
    cnt=[Counter() for _ in range(n)]
    for L,E in d['label_calibration']:
        pos={v:i for i,v in enumerate(L)}
        for j,v in enumerate(E): cnt[j][pos[v]]+=1
    perm=[c.most_common(1)[0][0] for c in cnt]; print('perm votes',[c.most_common(1)[0][1] for c in cnt]); assert sorted(perm)==list(range(n))
    P=np.array([t['probe'] for t in d['probe_tests']],float); T=len(P)
    Mc=np.zeros((T,n))
    for t,tt in enumerate(d['probe_tests']):
        for j,v in enumerate(tt['measured']): Mc[t,perm[j]]=v
    kmax=d['max_corrupt_per_channel']; A=np.zeros((n,n),int)
    random.seed(11)
    for v in range(n):
        best=None
        for _ in range(20000):
            S=random.sample(range(T),n)
            try: a=np.linalg.solve(P[S],Mc[S,v])
            except np.linalg.LinAlgError: continue
            ai=np.rint(a)
            if np.abs(a-ai).max()>1e-6 or ai.min()<0 or ai.max()>1 or ai[v]!=0: continue
            inl=int((np.abs(P@ai-Mc[:,v])<1e-9).sum())
            if best is None or inl>best[0]: best=(inl,ai)
            if inl>=T-kmax: break
        assert best and best[0]>=T-kmax,(v,best and best[0])
        A[v]=best[1].astype(int)
    assert (A==A.T).all(), 'asym'
    edges=sorted('%s>%s'%(nodes[i],nodes[j]) for i in range(n) for j in range(i+1,n) if A[i,j])
    print(len(edges),'edges')
    return ','.join(edges)+'|'+','.join(map(str,perm))
