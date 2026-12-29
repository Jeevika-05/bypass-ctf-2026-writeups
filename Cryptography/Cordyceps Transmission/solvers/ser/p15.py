import json,sys
sys.setrecursionlimit(10000)
e=json.load(open('page15.json'))['evidence'][0]['json'];C=e['costs'];n=len(C)
adj=[[] for _ in range(n)]
for a,b in e['edges']: adj[a].append(b);adj[b].append(a)
mn=[min(r) for r in C];suf=[sum(mn[i:]) for i in range(n+1)]
best=[10**9,None];col=[-1]*n
def rec(v,cost):
    if cost+suf[v]>=best[0]: return
    if v==n: best[0]=cost;best[1]=col[:];return
    for c in sorted(range(4),key=lambda c:c):
        if any(col[u]==c for u in adj[v] if u<v): continue
        col[v]=c;rec(v+1,cost+C[v][c]);col[v]=-1
rec(0,0)
ans='%d|%s'%(best[0],''.join(map(str,best[1])));print(ans);open('ans/15.txt','w').write(ans)
