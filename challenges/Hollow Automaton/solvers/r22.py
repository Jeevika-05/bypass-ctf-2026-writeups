from lib import *
def place():
    j=load(22,1,'placement.json');print([k for k in j]);P=j['placement'];D=j['distance'];I=j.get('interaction') or j.get('interactions') or j.get('coefficients');n=len(P)
    assert min(map(min,I))>=0
    order=sorted(range(n),key=lambda i:-sum(I[i]));best=[10**18,None,0]
    mins=[min(v for v in P[i] if v is not None) for i in range(n)]
    rest=[sum(mins[i] for i in order[k:]) for k in range(n+1)]
    a=[None]*n
    def dfs(k,cost,used):
        if k==n:
            if cost<best[0]:best[:]=[cost,a[:],1]
            elif cost==best[0]:best[2]+=1
            return
        i=order[k];opts=[]
        for s in range(n):
            if not used>>s&1 and P[i][s] is not None:
                c=cost+P[i][s]
                for q in order[:k]:c+=I[i][q]*D[s][a[q]]
                opts.append((c,s))
        for c,s in sorted(opts):
            if c+rest[k+1]>best[0]:continue
            a[i]=s;dfs(k+1,c,used|1<<s)
    dfs(0,0,0);assert best[2]==1
    return ','.join(map(str,best[1]))+'|%d'%best[0]
def choirs():
    j=load(22,2,'paired-shares.json');p=j['modulus'];R=[r for r in j['rows'] if r['unordered_pair']]
    V=lambda x:[pow(x,i,p) for i in range(8)]
    A=[V(r['x']) for r in R];S=[sum(r['unordered_pair'])%p for r in R]
    s=[int(v) for v in ransac(A,S,p,len(R)-j['bad_pairs'])]
    ev=lambda c,x:sum(k*pow(x,i,p) for i,k in enumerate(c))%p
    good=[r for r in R if ev(s,r['x'])==sum(r['unordered_pair'])%p];bad=sorted(r['x'] for r in R if r not in good);assert len(bad)==j['bad_pairs']
    for signs in range(128):
        b=[((good[i]['unordered_pair'][0]-good[i]['unordered_pair'][1])*(-1 if signs>>i&1 else 1))%p for i in range(8)]
        d=[int(v) for v in solve_mod([V(r['x']) for r in good[:8]],b,p)[:,0]]
        if all(ev(d,r['x']) in ((r['unordered_pair'][0]-r['unordered_pair'][1])%p,(r['unordered_pair'][1]-r['unordered_pair'][0])%p) for r in good):
            h=pow(2,-1,p);P=[(a+b)*h%p for a,b in zip(s,d)];Q=[(a-b)*h%p for a,b in zip(s,d)];lo,hi=sorted([P,Q])
            return '|'.join(','.join(map(str,v)) for v in (lo,hi,bad))
save(22,[place(),choirs()])
