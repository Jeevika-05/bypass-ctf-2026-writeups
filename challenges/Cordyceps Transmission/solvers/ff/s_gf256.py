import random, hashlib
def gmul(a,b):
    r=0
    while b:
        if b&1: r^=a
        a<<=1
        if a&0x100: a^=0x11b
        b>>=1
    return r
EXP=[0]*512; LOG=[0]*256
x=1
for i in range(255):
    EXP[i]=x; LOG[x]=i; x=gmul(x,3)
for i in range(255,512): EXP[i]=EXP[i-255]
def mul(a,b): return 0 if a==0 or b==0 else EXP[LOG[a]+LOG[b]]
def inv(a): return EXP[255-LOG[a]]
def solve_sys(X,Y):
    # solve X W = Y over GF256; X: k x k, Y: k x m. returns W or None
    k=len(X); m=len(Y[0]); A=[X[i][:]+Y[i][:] for i in range(k)]
    for c in range(k):
        pv=next((i for i in range(c,k) if A[i][c]),None)
        if pv is None: return None
        A[c],A[pv]=A[pv],A[c]; iv=inv(A[c][c]); A[c]=[mul(v,iv) for v in A[c]]
        for i in range(k):
            if i!=c and A[i][c]:
                f=A[i][c]; A[i]=[v^mul(f,w) for v,w in zip(A[i],A[c])]
    return [r[k:] for r in A]
def solve(d):
    pr=d['probes']; n=len(pr[0][0]); random.seed(6); best=None
    for _ in range(20000):
        S=random.sample(pr,n+1)
        W=solve_sys([x+[1] for x,y in S],[y for x,y in S])
        if W is None: continue
        pred=lambda x:[ (lambda c: __import__('functools').reduce(lambda a,b:a^b,[mul(v,w) for v,w in zip(x+[1],c)]))([W[i][j] for i in range(n+1)]) for j in range(n)]
        inl=sum(pred(x)==y for x,y in pr)
        if best is None or inl>best[0]: best=(inl,W)
        if inl>=len(pr)-11: break
    inl,W=best; print('inliers',inl,'of',len(pr))
    # inverse: y = x*W[:n] + b  -> x = (y-b) * Wl^-1
    Wl=[W[i] for i in range(n)]; b=W[n]
    I=[[1 if i==j else 0 for j in range(n)] for i in range(n)]
    Wi=solve_sys(Wl,I)  # Wl * Wi = I
    out=[]
    for y in d['target']:
        t=[a^c for a,c in zip(y,b)]
        out+=[__import__('functools').reduce(lambda a,c:a^c,[mul(t[j],Wi[j][i]) for j in range(n)]) for i in range(n)]
    while out and out[-1]==0: out.pop()
    msg=bytes(out); print(msg,hashlib.sha256(msg).hexdigest()==d['answer_sha256']); return msg.decode()
