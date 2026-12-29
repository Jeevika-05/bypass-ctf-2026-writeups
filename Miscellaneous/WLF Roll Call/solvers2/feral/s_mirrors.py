import random, itertools
def isprime(n):
    if n<2: return False
    i=2
    while i*i<=n:
        if n%i==0: return False
        i+=1
    return True
def lagrange(pts,p):
    # return coeffs constant-first of poly through pts
    k=len(pts); coef=[0]*k
    for i,(xi,yi) in enumerate(pts):
        num=[1]; den=1
        for j,(xj,_) in enumerate(pts):
            if j==i: continue
            num=[( (num[t-1] if t>0 else 0) - xj*(num[t] if t<len(num) else 0))%p for t in range(len(num)+1)]
            den=den*(xi-xj)%p
        f=yi*pow(den,-1,p)%p
        for t in range(k): coef[t]=(coef[t]+f*num[t])%p
    return coef
def ev(c,x,p):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
def sqrtmod(a,p):
    a%=p
    if a==0: return 0
    assert pow(a,(p-1)//2,p)==1,'nonresidue'
    if p%4==3: return pow(a,(p+1)//4,p)
    q=p-1;s=0
    while q%2==0: q//=2;s+=1
    z=2
    while pow(z,(p-1)//2,p)!=p-1: z+=1
    m=s;c=pow(z,q,p);t=pow(a,q,p);r=pow(a,(q+1)//2,p)
    while t!=1:
        i=0;tt=t
        while tt!=1: tt=tt*tt%p;i+=1
        b=pow(c,1<<(m-i-1),p);m=i;c=b*b%p;t=t*c%p;r=r*b%p
    return r
def solve(files):
    B=files['bench.json']; M=files['mirrors.json']; lo,hi=B['prime_interval']; deg=M['degree']
    best=None
    for p in range(lo,hi+1):
        if not isprime(p): continue
        c=sum((a*b+cc)%p==r for a,b,cc,r in B['register_tests'])
        if best is None or c>best[0]: best=(c,p)
    print('prime',best); p=best[1]; assert best[0]==len(B['register_tests'])-B['register_faults']
    # affine tag = gain*x+bias
    pts=B['tag_calibration']; fit=None
    for (x1,t1),(x2,t2) in itertools.combinations(pts,2):
        if x1==x2: continue
        g=(t1-t2)*pow(x1-x2,-1,p)%p; b=(t1-g*x1)%p
        if g==0: continue
        inl=sum((g*x+b)%p==t for x,t in pts)
        if fit is None or inl>fit[0]: fit=(inl,g,b)
    print('affine',fit); _,g,b=fit; gi=pow(g,-1,p)
    rows=[((r['tag']-b)*gi%p, (r['pair'][0]+r['pair'][1])%p, r['pair'][0]*r['pair'][1]%p) for r in M['rows']]
    random.seed(9); bestS=None
    for _ in range(5000):
        S=random.sample(rows,deg+1)
        if len({r[0] for r in S})<deg+1: continue
        c=lagrange([(r[0],r[1]) for r in S],p)
        inl=[i for i,r in enumerate(rows) if ev(c,r[0],p)==r[1]]
        if bestS is None or len(inl)>len(bestS[0]): bestS=(inl,c)
        if len(inl)>=len(rows)-M['corrupted_pairs']: break
    good,Sc=bestS; print('good rows',len(good),'of',len(rows)); assert len(good)==len(rows)-M['corrupted_pairs']
    Qp=lagrange([(rows[i][0],rows[i][2]) for i in good[:2*deg+1]],p)
    assert all(ev(Qp,rows[i][0],p)==rows[i][2] for i in good)
    # discriminant S^2-4Q
    D=[0]*(2*deg+1)
    for i,a in enumerate(Sc):
        for j,bb in enumerate(Sc): D[i+j]=(D[i+j]+a*bb)%p
    for i,a in enumerate(Qp): D[i]=(D[i]-4*a)%p
    h=[0]*(deg+1); h[deg]=sqrtmod(D[2*deg],p); inv2h=pow(2*h[deg],-1,p)
    for j in range(1,deg+1):
        s=D[2*deg-j]
        for i in range(1,j): s-=h[deg-i]*h[deg-j+i]
        h[deg-j]=s*inv2h%p
    # verify h^2 == D
    chk=[0]*(2*deg+1)
    for i,a in enumerate(h):
        for j,bb in enumerate(h): chk[i+j]=(chk[i+j]+a*bb)%p
    assert chk==D
    i2=pow(2,-1,p)
    f=[(Sc[t]+h[t])*i2%p for t in range(deg+1)]; gg=[(Sc[t]-h[t])*i2%p for t in range(deg+1)]
    for i in good:
        x=rows[i][0]; pair=sorted(M['rows'][i]['pair']); assert sorted([ev(f,x,p),ev(gg,x,p)])==pair
    lo_,hi_=sorted([f,gg])
    bad=sorted(rows[i][0] for i in range(len(rows)) if i not in set(good))
    return '%d,%d,%d|%s|%s|%s'%(p,g,b,','.join(map(str,lo_)),','.join(map(str,hi_)),','.join(map(str,bad)))
