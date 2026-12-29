import itertools, random, numpy as np
def solve(d):
    F=d['features']; B=d['bound']; rows=d['rows']; n=len(rows)
    X=np.array([r['features'] for r in rows],float); y=np.array([r['output'] for r in rows],float)
    random.seed(7); found=[]
    for (p,q) in itertools.combinations(range(F),2):
        M=np.column_stack([np.ones(n),X,X[:,p]*X[:,q]])
        best=None
        for _ in range(3000):
            S=random.sample(range(n),8)
            try: c=np.linalg.solve(M[S],y[S])
            except np.linalg.LinAlgError: continue
            ci=np.rint(c)
            if np.abs(c-ci).max()>1e-6 or np.abs(ci).max()>B or ci[-1]==0: continue
            inl=int((np.abs(M@ci-y)<1e-9).sum())
            if best is None or inl>best[0]: best=(inl,ci)
        if best and best[0]>=n-d['corrupt_rows']: found.append((best[0],(p,q),best[1]))
    print([(f[0],f[1],f[2].tolist()) for f in found])
    assert len(found)==1
    inl,(p,q),ci=found[0]
    M=np.column_stack([np.ones(n),X,X[:,p]*X[:,q]]); bad=[rows[i]['id'] for i in range(n) if abs(M@ci-y)[i]>1e-9]
    assert len(bad)==d['corrupt_rows']
    return '%d,%d|%s|%s'%(p,q,','.join(str(int(v)) for v in ci),','.join(sorted(bad)))
