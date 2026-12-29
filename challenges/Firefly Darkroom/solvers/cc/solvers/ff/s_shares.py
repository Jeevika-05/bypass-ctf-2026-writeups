import random, hashlib
from s_recurrence import solve_mod
def solve(d):
    p=d['p']; xs=[]
    for u,v,w in d['shares']:
        c=[x for x in range(1,101) if (x*x+17*x+9)%p==u and (x**3+3*x)%p==v]
        xs.append((c[0] if c else None,w))
    print('unmapped',sum(x is None for x,_ in xs))
    pts=[(x,w) for x,w in xs if x is not None]; deg=11; random.seed(3); best=None
    for _ in range(50000):
        S=random.sample(pts,deg+1)
        if len({x for x,_ in S})<deg+1: continue
        c=solve_mod([[pow(x,i,p) for i in range(deg+1)] for x,_ in S],[w for _,w in S],p)
        if c is None: continue
        inl=sum(sum(c[i]*pow(x,i,p) for i in range(deg+1))%p==w for x,w in pts)
        if best is None or inl>best[0]: best=(inl,c)
        if inl>=len(d['shares'])-9: break
    print('inliers',best[0],'of',len(d['shares']))
    ans=','.join(map(str,best[1])); print(hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
