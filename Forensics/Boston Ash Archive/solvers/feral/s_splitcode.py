import random, hashlib
from s_recurrence import solve_mod
def solve(d):
    p=d['p']; obs=d['observations']; random.seed(3); best=None
    for _ in range(20000):
        S=random.sample(obs,9)
        rows=[[pow(x,i,p) for i in range(9)] for x,y in S]; rhs=[(y-pow(x,9,p))%p for x,y in S]
        c=solve_mod(rows,rhs,p)
        if c is None: continue
        P=lambda x:(pow(x,9,p)+sum(c[i]*pow(x,i,p) for i in range(9)))%p
        inl=sum(P(x)==y for x,y in obs)
        roots=[x for x in range(p) if P(x)==0]
        if len(roots)==9 and (best is None or inl>best[0]): best=(inl,roots)
        if best and best[0]>=len(obs)-5: break
    print('inliers',best[0],'of',len(obs))
    ans=','.join(map(str,sorted(best[1])))
    print('sha ok',hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
