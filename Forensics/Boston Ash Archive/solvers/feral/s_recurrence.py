import random
def solve_mod(rows,rhs,p):
    n=len(rows[0]); A=[r[:]+[b] for r,b in zip(rows,rhs)]
    r=0
    for c in range(n):
        piv=None
        for i in range(r,len(A)):
            if A[i][c]%p: piv=i;break
        if piv is None: return None
        A[r],A[piv]=A[piv],A[r]
        inv=pow(A[r][c],-1,p); A[r]=[x*inv%p for x in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:
                f=A[i][c]; A[i]=[(x-f*y)%p for x,y in zip(A[i],A[r])]
        r+=1
    return [A[i][n] for i in range(n)]
def solve(d):
    p=d['modulus']; k=d['order']; eqs=[]
    for t in d['traces']:
        for m in range(k,len(t)):
            eqs.append(([t[m-1-j] for j in range(k)], t[m]))
    best=None
    random.seed(1)
    for _ in range(200000):
        S=random.sample(eqs,k)
        c=solve_mod([e[0] for e in S],[e[1] for e in S],p)
        if c is None: continue
        sc=sum(1 for e in eqs if sum(a*b for a,b in zip(c,e[0]))%p==e[1])
        if best is None or sc>best[0]: best=(sc,c)
        if sc>len(eqs)*0.3 and sc>=len(d['traces'])*3: break
    sc,c=best
    # sanity: each trace should have at most mostly consistent
    seq=list(d['terminal_seed']); out=[]
    for _ in range(d['forecast_count']):
        v=sum(c[j]*seq[-1-j] for j in range(k))%p; seq.append(v); out.append(v)
    print('consistent eqs',sc,'of',len(eqs))
    return ','.join(map(str,c))+'|'+','.join(map(str,out))
