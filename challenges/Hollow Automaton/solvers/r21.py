from lib import *
def cell():
    j=load(21,1);p=j['p'];P=j['probes']
    x=solve_mod([[s,i] for s,i,n in P],[n for s,i,n in P],p);assert x is not None
    a,b=int(x[0,0]),int(x[1,0]);assert all((a*s+b*i-n)%p==0 for s,i,n in P)
    S=j['terminal']
    for i in j['inputs'][::-1]:S=(S-b*i)*pow(a,-1,p)%p
    return chk(j,str(S))
def stable():
    j=load(21,2,'preferences.json');L=j['left_preferences'];R=j['right_preferences'];C=j['costs'];n=len(L)
    lr=[{v:i for i,v in enumerate(p)} for p in L];rr=[{v:i for i,v in enumerate(p)} for p in R];best=None
    for q in itertools.permutations(range(n)):
        inv=[0]*n
        for l,r in enumerate(q):inv[r]=l
        if any(lr[l][r]<lr[l][q[l]] and rr[r][l]<rr[r][inv[r]] for l in range(n) for r in range(n)):continue
        k=(sum(C[l][q[l]] for l in range(n)),q)
        if best is None or k<best:best=k
    return '%d|%s'%(best[0],','.join(map(str,best[1])))
save(21,[cell(),stable()])
