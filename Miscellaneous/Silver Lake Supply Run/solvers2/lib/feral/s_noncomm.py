import itertools, hashlib
from collections import Counter
def solve(d):
    p=d['p']; by={}
    for L,b,a in d['probes']: by.setdefault(L,[]).append((b,a))
    ops={}
    for L,pr in by.items():
        cnt=Counter()
        for b,a in pr:
            diff=[k for k in range(5) if b[k]!=a[k]]
            if len(diff)==1: cnt[diff[0]]+=1
        i=cnt.most_common(1)[0][0]; best=None
        for j in range(5):
            if j==i: continue
            pts=[(b[j],(a[i]-b[i])%p) for b,a in pr]
            for (x1,y1),(x2,y2) in itertools.combinations(pts,2):
                if x1==x2: continue
                a_=(y1-y2)*pow(x1-x2,-1,p)%p
                if a_==0: continue
                b_=(y1-a_*x1)%p
                inl=sum((a_*x+b_)%p==y for x,y in pts)
                if best is None or inl>best[0]: best=(inl,j,a_,b_)
        ops[L]=(i,)+best[1:]; print(L,'i',i,'j,a,b',best[1:],'inliers',best[0],'of',len(pr))
    c=list(d['terminal'])
    for L in reversed(d['program']):
        i,(inl,j,a,b)=ops[L][0],(0,)+ops[L][1:]
        c[i]=(c[i]-(a*c[j]+b))%p
    ans=','.join(map(str,c)); print('sha ok',hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
