from functools import lru_cache
def solve(d):
    C=d['costs']; n=len(C); start,end=0,n-1
    need=[0]*n
    for a,b in d['precedence']: need[b]|=1<<a
    full=(1<<n)-1
    @lru_cache(None)
    def best(u,m):
        if u==end: return 0 if m==full else 10**12
        r=10**12
        for v in range(n):
            if C[u][v] is None or (m>>v)&1 or need[v]&~m: continue
            r=min(r,C[u][v]+best(v,m|1<<v))
        return r
    total=best(start,1); assert total<10**12
    path=[start]; u,m,left=start,1,total
    while u!=end:
        v=next(v for v in range(n) if C[u][v] is not None and not (m>>v)&1 and not need[v]&~m and C[u][v]+best(v,m|1<<v)==left)
        left-=C[u][v]; u=v; m|=1<<v; path.append(v)
    return '%d|%s'%(total,','.join(map(str,path)))
