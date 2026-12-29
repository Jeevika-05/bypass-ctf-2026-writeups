import sys
sys.setrecursionlimit(10000)
def solve(d):
    n=len(d['costs']); adj=[set() for _ in range(n)]
    for a,b in d['edges']: adj[a].add(b); adj[b].add(a)
    K=len(d['costs'][0]); mins=[min(c) for c in d['costs']]
    suf=[0]*(n+1)
    for i in range(n-1,-1,-1): suf[i]=suf[i+1]+mins[i]
    best=[None,None]; col=[-1]*n
    def dfs(i,c):
        if best[0] is not None and c+suf[i]>best[0]: return
        if i==n:
            if best[0] is None or c<best[0]: best[0]=c; best[1]=col[:]
            return
        for k in sorted(range(K),key=lambda k:k):
            if any(col[j]==k for j in adj[i] if j<i): continue
            col[i]=k; dfs(i+1,c+d['costs'][i][k]); col[i]=-1
    dfs(0,0)
    return '%d|%s'%(best[0],''.join(map(str,best[1])))
