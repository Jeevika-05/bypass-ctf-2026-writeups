import sys
sys.setrecursionlimit(100000)
def solve(d):
    a=d['first']; b=d['second']; S=d['substitution']; De=d['deletion']; In=d['insertion']; n=len(a); m=len(b)
    INF=10**9; C=[[INF]*(m+1) for _ in range(n+1)]; C[n][m]=0
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m: continue
            best=INF
            if i<n: best=min(best,De[a[i]]+C[i+1][j])
            if j<m: best=min(best,In[b[j]]+C[i][j+1])
            if i<n and j<m: best=min(best,S[a[i]][b[j]]+C[i+1][j+1])
            C[i][j]=best
    i=j=0; ops=[]
    while i<n or j<m:
        for op in 'DIM':   # lexicographic order
            if op=='D' and i<n and De[a[i]]+C[i+1][j]==C[i][j]: ops.append('D'); i+=1; break
            if op=='I' and j<m and In[b[j]]+C[i][j+1]==C[i][j]: ops.append('I'); j+=1; break
            if op=='M' and i<n and j<m and S[a[i]][b[j]]+C[i+1][j+1]==C[i][j]: ops.append('M'); i+=1; j+=1; break
    return '%d|%s'%(C[0][0],''.join(ops))
