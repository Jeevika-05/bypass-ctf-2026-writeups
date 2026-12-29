import hashlib, itertools
def solve(d):
    p=d['p']; pr=d['probes']
    for order in itertools.permutations(range(3)):   # (state, input, next) assignment
        P=[(x[order[0]],x[order[1]],x[order[2]]) for x in pr]
        best=None
        for (s1,u1,t1),(s2,u2,t2) in itertools.combinations(P,2):
            det=(s1*u2-s2*u1)%p
            if det==0: continue
            a=(t1*u2-t2*u1)*pow(det,-1,p)%p; b=(s1*t2-s2*t1)*pow(det,-1,p)%p
            inl=sum((a*s+b*u-t)%p==0 for s,u,t in P)
            if best is None or inl>best[0]: best=(inl,a,b)
        if best[0]>=len(pr)-3:
            print('order',order,best,len(pr)); _,a,b=best
            S=d['terminal']
            for u in reversed(d['inputs']): S=(S-b*u)*pow(a,-1,p)%p
            ans=str(S); ok=hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']; print('sha',ok)
            if ok: return ans
    raise Exception('none')
