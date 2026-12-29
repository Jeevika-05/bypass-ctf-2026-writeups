from lib import *
def mob():
    j=load(42,1);p=j['p'];P=j['probes']
    pt=lambda v:(1,0) if v==p else (v,1)
    E=[]
    for x,y in P:
        X,Z=pt(x);Y,W=pt(y);E.append([-W*X%p,-W*Z%p,Y*X%p,Y*Z%p])
    A=np.array(E);rnd=random.Random(1)
    while 1:
        s=rnd.sample(E,3);sol=None
        for fix in range(4):
            r=solve_mod([[v for i,v in enumerate(e) if i!=fix] for e in s],[(-e[fix])%p for e in s],p)
            if r is not None:sol=[int(v) for v in r[:,0]];sol.insert(fix,1);break
        if sol and int(((A@sol)%p==0).sum())>=len(P)-9:break
    a,b,c,d=sol
    def inv(y):
        Y,W=pt(y);X=(d*Y-b*W)%p;Z=(a*W-c*Y)%p
        return p if not Z else X*pow(Z,-1,p)%p
    return chk(j,''.join(chr(inv(y)) for y in j['target']).rstrip('\0'))
def mirr():
    B=load(42,2,'bench.json');M=load(42,2,'mirrors.json')
    lo,hi=B['prime_interval'];T=B['register_tests']
    ps=[q for q in range(lo,hi+1) if all(q%f for f in range(2,260)) and sum((a*b+c)%q==r for a,b,c,r in T)>=len(T)-B['register_faults']];assert len(ps)==1;p=ps[0]
    C=B['tag_calibration']
    for (x,t),(u,v) in itertools.combinations(C,2):
        if (x-u)%p:
            g=(t-v)*pow(x-u,-1,p)%p;h=(t-g*x)%p
            if g and sum((g*a+h-b)%p==0 for a,b in C)>=len(C)-B['tag_faults']:break
    R=[((r['tag']-h)*pow(g,-1,p)%p,r['pair']) for r in M['rows'] if r['pair']];n=M['degree']+1
    V=lambda x:[pow(x,i,p) for i in range(n)]
    s=[int(v) for v in ransac([V(x) for x,_ in R],[sum(q)%p for _,q in R],p,len(R)-M['corrupted_pairs'])]
    ev=lambda c,x:sum(k*pow(x,i,p) for i,k in enumerate(c))%p
    good=[(x,q) for x,q in R if ev(s,x)==sum(q)%p];bad=sorted(x for x,q in R if ev(s,x)!=sum(q)%p)
    for signs in range(1<<(n-1)):
        b=[((good[i][1][0]-good[i][1][1])*(-1 if signs>>i&1 else 1))%p for i in range(n)]
        d=[int(v) for v in solve_mod([V(x) for x,_ in good[:n]],b,p)[:,0]]
        if all(ev(d,x) in ((q[0]-q[1])%p,(q[1]-q[0])%p) for x,q in good):
            h2=pow(2,-1,p);lo_,hi_=sorted([[(a+c)*h2%p for a,c in zip(s,d)],[(a-c)*h2%p for a,c in zip(s,d)]])
            cs=lambda v:','.join(map(str,v));return '%d,%d,%d|%s|%s|%s'%(p,g,h,cs(lo_),cs(hi_),cs(bad))
save(42,[mob(),mirr()])
