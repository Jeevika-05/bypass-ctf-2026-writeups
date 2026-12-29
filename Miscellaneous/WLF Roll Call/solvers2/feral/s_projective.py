import random, hashlib, itertools
INF=257
def nullspace(rows,p):
    n=len(rows[0]); A=[r[:] for r in rows]; piv=[]; r=0
    for c in range(n):
        pr=None
        for i in range(r,len(A)):
            if A[i][c]%p: pr=i;break
        if pr is None: continue
        A[r],A[pr]=A[pr],A[r]; inv=pow(A[r][c],-1,p); A[r]=[x*inv%p for x in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]: f=A[i][c]; A[i]=[(x-f*y)%p for x,y in zip(A[i],A[r])]
        piv.append(c); r+=1
    free=[c for c in range(n) if c not in piv]
    if len(free)!=1: return None
    f=free[0]; v=[0]*n; v[f]=1
    for i,c in enumerate(piv): v[c]=(-A[i][f])%p
    return v
def row(x,y,p):
    # y*(c x+d) = a x+b
    if y==INF: return [0,0,x%p,1]
    return [x%p,1,(-y*x)%p,(-y)%p]
def apply(m,x,p):
    a,b,c,d=m
    if x==INF: num,den=a,c
    else: num,den=(a*x+b)%p,(c*x+d)%p
    if den%p==0: return INF
    return num*pow(den,-1,p)%p
def solve(d):
    p=d['p']; pr=d['probes']; random.seed(2); best=None
    for _ in range(30000):
        S=random.sample(pr,3); m=nullspace([row(x,y,p) for x,y in S],p)
        if m is None or (m[0]*m[3]-m[1]*m[2])%p==0: continue
        inl=sum(apply(m,x,p)==y for x,y in pr)
        if best is None or inl>best[0]: best=(inl,m)
        if inl>=len(pr)-9: break
    inl,m=best; print('inliers',inl,'of',len(pr))
    a,b,c,dd=m; inv=[dd,(-b)%p,(-c)%p,a]
    for name,mm in (('inv',inv),('fwd',m)):
        out=[apply(mm,t,p) for t in d['target']]
        try: msg=bytes(out).decode()
        except Exception: continue
        print(name,msg)
        if hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']: return msg
    raise Exception('no sha match')
