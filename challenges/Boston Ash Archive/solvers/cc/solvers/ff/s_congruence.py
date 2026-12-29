import random, hashlib
from s_recurrence import solve_mod
def solve(d):
    res=[]; random.seed(2)
    for t in d['tables']:
        p=t['p']; rows=t['rows']; best=None
        for _ in range(20000):
            S=random.sample(rows,5)
            x=solve_mod([r[:5] for r in S],[r[5] for r in S],p)
            if x is None: continue
            inl=sum(sum(a*b for a,b in zip(r[:5],x))%p==r[5]%p for r in rows)
            if best is None or inl>best[0]: best=(inl,x)
            if inl>=len(rows)-3: break
        print('p',p,'inliers',best[0],'of',len(rows)); res.append((p,best[1]))
    # CRT
    out=[]
    for i in range(5):
        x,m=0,1
        for p,sol in res:
            r=sol[i]%p; k=((r-x)*pow(m,-1,p))%p; x+=m*k; m*=p
        out.append(x)
    ans=','.join(map(str,out)); print(ans,hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
