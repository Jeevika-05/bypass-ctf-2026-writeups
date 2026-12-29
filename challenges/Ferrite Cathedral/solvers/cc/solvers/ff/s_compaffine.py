import random, hashlib
from s_recurrence import solve_mod
def solve(d):
    p=d['p']; pr=d['probes']; n=len(pr[0][0]); random.seed(8); best=None
    for _ in range(20000):
        S=random.sample(pr,n+1)
        X=[x+[1] for x,y in S]
        # solve X * W = Y  column by column (W is (n+1) x n)
        W=[]
        for c in range(n):
            col=solve_mod(X,[y[c] for x,y in S],p)
            if col is None: W=None;break
            W.append(col)
        if W is None: continue
        pred=lambda x:[sum(W[c][i]*(x+[1])[i] for i in range(n+1))%p for c in range(n)]
        inl=sum(pred(x)==y for x,y in pr)
        if best is None or inl>best[0]: best=(inl,W)
        if inl>=len(pr)-5: break
    inl,W=best; print('inliers',inl,'of',len(pr))
    # invert affine: y = A x + b with A[c][i]=W[c][i], b[c]=W[c][n]
    A=[row[:n] for row in W]; b=[row[n] for row in W]
    from fractions import Fraction
    M=[A[i][:]+[(1 if i==j else 0) for j in range(n)] for i in range(n)]
    for c in range(n):
        pv=next(i for i in range(c,n) if M[i][c]%p); M[c],M[pv]=M[pv],M[c]
        iv=pow(M[c][c],-1,p); M[c]=[x*iv%p for x in M[c]]
        for i in range(n):
            if i!=c and M[i][c]: f=M[i][c]; M[i]=[(x-f*y)%p for x,y in zip(M[i],M[c])]
    Ai=[r[n:] for r in M]
    out=[]
    for y in d['target']:
        t=[(y[c]-b[c])%p for c in range(n)]
        out+=[sum(Ai[i][c]*t[c] for c in range(n))%p for i in range(n)]
    while out and out[-1]==0: out.pop()
    msg=bytes(out); print(msg, hashlib.sha256(msg).hexdigest()==d['answer_sha256'])
    return msg.decode()
