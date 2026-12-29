import json,functools
e=json.load(open('page14.json'))['evidence'][0]['json'];C=e['costs'];n=len(C);pre=e['precedence']
need=[0]*n
for a,b in pre: need[b]|=1<<a
INF=10**9
@functools.lru_cache(None)
def f(mask,last):  # min cost to finish visiting remaining from last, ending at n-1
    if mask==(1<<n)-1: return 0 if last==n-1 else INF
    best=INF
    for v in range(n):
        if mask>>v&1 or C[last][v] is None: continue
        if need[v]&~mask: continue
        if v==n-1 and mask|1<<v!=(1<<n)-1: continue
        best=min(best,C[last][v]+f(mask|1<<v,v))
    return best
tot=f(1,0);path=[0];mask=1;last=0
while mask!=(1<<n)-1:
    for v in range(n):
        if mask>>v&1 or C[last][v] is None or need[v]&~mask: continue
        if v==n-1 and mask|1<<v!=(1<<n)-1: continue
        if C[last][v]+f(mask|1<<v,v)==f(mask,last): path.append(v);mask|=1<<v;last=v;break
print(tot,path)
ans='%d|%s'%(tot,','.join(map(str,path)));print(ans);open('ans/14.txt','w').write(ans)
