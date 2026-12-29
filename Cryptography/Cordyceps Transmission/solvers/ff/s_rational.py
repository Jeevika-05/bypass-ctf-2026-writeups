import random
from s_recurrence import solve_mod
def solve(d):
    p=d['prime']; nd=d['numerator_degree']; dd=d['denominator_degree']; rows=d['rows']
    nu=nd+1+dd
    def eq(x,y): return [pow(x,i,p) for i in range(nd+1)]+[(-y*pow(x,j,p))%p for j in range(dd)], (y*pow(x,dd,p))%p
    E=[eq(x,y) for x,y in rows]
    random.seed(5); best=None
    for _ in range(20000):
        S=random.sample(range(len(rows)),nu)
        sol=solve_mod([E[i][0] for i in S],[E[i][1] for i in S],p)
        if sol is None: continue
        inl=[i for i in range(len(rows)) if sum(a*b for a,b in zip(E[i][0],sol))%p==E[i][1]]
        if best is None or len(inl)>len(best[0]): best=(inl,sol)
        if len(inl)>=len(rows)-d['faults']: break
    inl,sol=best
    print('inliers',len(inl),'of',len(rows),'faults',d['faults'])
    # refit using all inliers (should agree)
    num=sol[:nd+1]; den=sol[nd+1:]+[1]
    bad=sorted(rows[i][0] for i in range(len(rows)) if i not in set(inl))
    assert len(bad)==d['faults']
    return '%s|%s|%s'%(','.join(map(str,num)),','.join(map(str,den)),','.join(map(str,bad)))
