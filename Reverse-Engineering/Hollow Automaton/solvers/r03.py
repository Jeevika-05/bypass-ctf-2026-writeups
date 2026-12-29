from lib import *
def bus():
    j=load(3,1);rows=j['assembly'];m=None
    # slot -> (logical index, mask) by majority
    mp=[]
    for s in range(4):
        c,l,k=max((c,l,k) for l in range(4) for k,c in Counter(L[l]^P[s] for L,P in rows).most_common(1));mp.append((l,k));print(s,l,k,c)
    def dec(p):
        o=[0]*4
        for s,(l,k) in enumerate(mp):o[l]=p[s]^k
        return o
    T=[(b,[dec(p) for p in ph],e) for b,ph,e in j['traces']];prog=[dec(p) for p in j['program']]
    print(Counter(x[0] for x in prog),max(max(x[1:]) for x in prog));ops=sorted({x[0] for x in prog})
    def fw(r,ins,m):
        r=list(r)
        for o,a,b,c in ins:
            k=m[o]
            if k==0:r[a]^=r[b]^r[c]
            elif k==1:r[a]=(r[a]+r[b]-r[c])&255
            elif k==2:n=r[b]&7;r[a]=((r[a]<<n)|(r[a]>>(8-n)))&255
            else:r[a],r[b]=r[b],r[a]
        return r
    best=max((sum(fw(b,i,dict(zip(ops,q)))==e for b,i,e in T),q) for q in itertools.permutations(range(4)));print(best,len(T))
    m=dict(zip(ops,best[1]));r=list(j['terminal'])
    for o,a,b,c in reversed(prog):
        k=m[o]
        if k==0:r[a]^=r[b]^r[c]
        elif k==1:r[a]=(r[a]-r[b]+r[c])&255
        elif k==2:n=r[b]&7;r[a]=((r[a]>>n)|(r[a]<<(8-n)))&255
        else:r[a],r[b]=r[b],r[a]
    return chk(j,bytes(r).hex())
def quad():
    j=load(3,2);p=j['p'];pr=list(itertools.combinations(range(7),2))
    A=[[1]+x+[x[a]*x[b]%p for a,b in pr] for x,_ in j['probes']];y=[v for _,v in j['probes']]
    return chk(j,','.join(map(str,ransac(A,y,p,len(A)-18))))
if __name__=='__main__':save(3,[bus(),quad()])
