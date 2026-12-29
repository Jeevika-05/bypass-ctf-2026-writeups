import random, zlib
import numpy as np
def solve(dd):
    d=dd['impulse-calibration.json']; r=dd['shuffled-ring.json']; tr=d['trials']; L=d['kernel_length']
    A=np.array([t[1:]+[1] for t,_ in tr],float); b=np.array([y-t[0] for t,y in tr],float)
    rnd=random.Random(1); cr=d['coefficient_range']; br=d['bias_range']
    for it in range(200000):
        idx=rnd.sample(range(len(tr)),L)
        if abs(np.linalg.det(A[idx]))<0.5: continue
        s=np.linalg.solve(A[idx],b[idx]); v=np.rint(s)
        if np.abs(s-v).max()>1e-6 or v[:-1].min()<cr[0] or v[:-1].max()>cr[1] or not br[0]<=v[-1]<=br[1]: continue
        if (np.abs(A@v-b)<0.5).sum()>=len(tr)-d['faults']: break
    else: raise SystemExit('no kernel')
    c=[1]+[int(q) for q in v[:-1]]; bias=int(v[-1]); print(' kernel',c,bias,'iters',it)
    y=r['samples']; hits=[]
    for rot in range(len(y)):
        x=list(r['history_oldest_first']); ys=y[rot:]+y[:rot]
        for s in ys:
            n=s-bias-sum(c[k]*x[-k] for k in range(1,L))
            if not 0<=n<128: break
            x.append(n)
        else:
            msg=bytes(x[L-1:])
            if zlib.crc32(msg)==r['message_crc32']: hits.append((rot,msg))
    assert len(hits)==1,hits
    print(' rotation',hits[0][0])
    return hits[0][1].decode()+'|'+','.join(map(str,c+[bias]))
