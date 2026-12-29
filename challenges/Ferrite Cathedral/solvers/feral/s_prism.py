import random, zlib
from collections import Counter
def solve(files):
    cal=files['calibration.json']; cap=files['capture.json']; p=cal['modulus']; n=6
    cnt=[Counter() for _ in range(n)]
    for x in cal['channel_labels']:
        pos={v:i for i,v in enumerate(x['canonical'])}
        for j,v in enumerate(x['exported']): cnt[j][pos[v]]+=1
    perm=[c.most_common(1)[0][0] for c in cnt]; print('perm',perm,[c.most_common(1)[0][1] for c in cnt]); assert sorted(perm)==list(range(n))
    def canon(e):
        y=[0]*n
        for j,v in enumerate(e): y[perm[j]]=v
        return y
    smp=[(s['id'],s['stimulus'],canon(s['exported'])) for s in cal['samples']]
    def inv_matrix(M):
        k=len(M); A=[r[:]+[1 if i==j else 0 for j in range(k)] for i,r in enumerate(M)]
        for c in range(k):
            pv=next((i for i in range(c,k) if A[i][c]%p),None)
            if pv is None: return None
            A[c],A[pv]=A[pv],A[c]; iv=pow(A[c][c],-1,p); A[c]=[x*iv%p for x in A[c]]
            for i in range(k):
                if i!=c and A[i][c]: f=A[i][c]; A[i]=[(x-f*y)%p for x,y in zip(A[i],A[c])]
        return [r[k:] for r in A]
    random.seed(4); best=None
    for _ in range(5000):
        S=random.sample(smp,n+1)
        X=[s[1]+[1] for s in S]; Xi=inv_matrix(X)
        if Xi is None: continue
        # W (7x6) = Xi * Y ; y = [x 1] W
        W=[[sum(Xi[i][k]*S[k][2][c] for k in range(n+1))%p for c in range(n)] for i in range(n+1)]
        pred=lambda x:[sum((x+[1])[i]*W[i][c] for i in range(n+1))%p for c in range(n)]
        bad=[s[0] for s in smp if pred(s[1])!=s[2]]
        if best is None or len(bad)<len(best[0]): best=(bad,W)
        if len(bad)<=cal['sample_faults']: break
    bad,W=best; print('bad',bad); assert len(bad)==cal['sample_faults']
    # linear part Wl (rows 0..5), bias row 6 : y = x*Wl + b
    Wl=[W[i] for i in range(n)]; b=W[n]; Wi=inv_matrix(Wl); assert Wi
    prev=cap['initial_feedback']; out=[]
    for blk in cap['blocks']:
        y=canon(blk); u=[(y[c]-b[c])%p for c in range(n)]
        x=[sum(u[c]*Wi[c][r] for c in range(n))%p for r in range(n)]   # row-vector times inverse
        pt=[(x[i]-prev[i])%p for i in range(n)]; out+=pt; prev=y
    A=cap['alphabet']; msg=''.join(A[v] for v in out); print(msg)
    for k in range(len(msg),0,-1):
        if zlib.crc32(msg[:k].encode())==cap['crc32']: print('crc matches prefix',k); break
    return msg+'|'+','.join(sorted(bad))
