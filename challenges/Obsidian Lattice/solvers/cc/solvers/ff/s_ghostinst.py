import random
import numpy as np
def solve(dd):
    cal=dd['calibration.json']; A=dd['instrument-a.json']; B=dd['instrument-b.json']
    fp=cal['feature_pairs']; perm=[]
    for j in range(8):
        sc=sorted(((sum(p['sensor_b'][j]==p['canonical'][i] for p in fp),i) for i in range(8)),reverse=True)
        assert sc[0][0]>=len(fp)-cal['feature_pair_faults'] and sc[1][0]<sc[0][0]; perm.append(sc[0][1])
    q=cal['quantum']; pairs=[]
    for g in cal['gain_options']:
        for b in range(cal['bias_bounds'][0],cal['bias_bounds'][1]+1):
            bad=sum((g*r['level']+b)//q*q!=r['reading'] for r in cal['gain_calibration'])
            if bad<=cal['gain_faults']: pairs.append((g,b,bad))
    print(' perm',perm,'gain/bias',pairs); assert len(pairs)==1
    g,bias,_=pairs[0]
    XA=np.array([[1]+r['features'] for r in A['rows']]); yA=np.array([r['reading'] for r in A['rows']])
    XB=np.zeros((len(B['rows']),9),int); XB[:,0]=1
    for k,r in enumerate(B['rows']):
        for j in range(8): XB[k,1+perm[j]]=r['features'][j]
    yB=np.array([r['reading'] for r in B['rows']])
    rnd=random.Random(2); found={}
    for it in range(200000):
        idx=rnd.sample(range(len(yA)),9); M=XA[idx].astype(float)
        if abs(np.linalg.det(M))<0.5: continue
        s=np.linalg.solve(M,yA[idx].astype(float)); v=np.rint(s).astype(int)
        if np.abs(s-v).max()>1e-6 or np.abs(v).max()>27: continue
        cnt=int((XA@v==yA).sum())
        if cnt>=12: found[tuple(v)]=cnt
    res=[]
    for v,cnt in found.items():
        c=np.array(v); badA=[r['id'] for r,ok in zip(A['rows'],XA@c==yA) if not ok]
        okB=(g*(XB@c)+bias)//q*q==yB
        badB=[r['id'] for r,ok in zip(B['rows'],okB) if not ok]
        print(' model',v,'A bad',len(badA),'B bad',len(badB))
        if len(badA)==A['bad_count'] and len(badB)==B['bad_count']: res.append((v,badA+badB))
    assert len(res)==1
    v,bad=res[0]
    return '%s|%s|%d,%d|%s'%(','.join(map(str,v)),','.join(map(str,perm)),g,bias,','.join(sorted(bad)))
