from lib import *
def alpha():
    j=load(32,1);p=251;P=j['probes']
    best=None
    for a in range(p):
        for per in range(5,11):
            v=[Counter() for _ in range(per)];n=0
            for m,c in P:
                for i in range(1,len(m)):v[i%per][(c[i]-m[i]-a*c[i-1])%p]+=1;n+=1
            k=[x.most_common(1)[0][0] for x in v];e=n-sum(x.most_common(1)[0][1] for x in v)
            if best is None or e<best[0]:best=(e,a,per,k)
    e,a,per,k=best;iv=Counter((c[0]-m[0]-k[0])*pow(a,-1,p)%p for m,c in P).most_common(1)[0][0];print(e,a,per)
    out='';prev=iv
    for i,c in enumerate(j['target']):out+=chr((c-k[i%per]-a*prev)%p);prev=c
    return chk(j,out)
def ghost():
    j=load(32,2,'calibration.json');A=load(32,2,'instrument-a.json');B=load(32,2,'instrument-b.json');F=j['feature_pairs']
    perm=[max(range(8),key=lambda k:sum(f['sensor_b'][i]==f['canonical'][k] for f in F)) for i in range(8)];assert sorted(perm)==list(range(8))
    G=j['gain_calibration'];q=j['quantum']
    gb=[(g,b) for g in j['gain_options'] for b in range(j['bias_bounds'][0],j['bias_bounds'][1]+1) if sum((g*r['level']+b)//q*q==r['reading'] for r in G)>=len(G)-j['gain_faults']];print('gain/bias',gb)
    X=np.array([[1]+r['features'] for r in A['rows']]);y=np.array([r['reading'] for r in A['rows']]);p=1000003
    XB=np.zeros((len(B['rows']),9),np.int64);XB[:,0]=1
    for n,r in enumerate(B['rows']):
        for i,k in enumerate(perm):XB[n,1+k]=r['features'][i]
    yB=np.array([r['reading'] for r in B['rows']]);rng=np.random.default_rng(1);seen=set();need=len(yB)-B['bad_count']
    for t in range(400000):
        i=rng.choice(len(y),9,replace=False);s=np.linalg.solve if False else None
        try:w=np.linalg.solve(X[i].astype(float),y[i].astype(float))
        except np.linalg.LinAlgError:continue
        r=np.rint(w).astype(int)
        if np.abs(w-r).max()>1e-6 or np.abs(r).max()>27 or tuple(r) in seen:continue
        seen.add(tuple(r));okA=X@r==y
        if okA.sum()!=len(y)-A['bad_count']:continue
        for g,b in gb:
            okB=(g*(XB@r)+b)//q*q==yB
            if okB.sum()==need:
                bad=[x['id'] for x,o in zip(A['rows'],okA) if not o]+[x['id'] for x,o in zip(B['rows'],okB) if not o]
                return '%s|%s|%d,%d|%s'%(','.join(map(str,r)),','.join(map(str,perm)),g,b,','.join(sorted(bad)))
a=alpha();g=ghost();assert g;save(32,[a,g])
