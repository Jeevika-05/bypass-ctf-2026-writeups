import json
d=json.load(open('page09.json'))['evidence'][0]['json']
a,b=d['first'],d['second'];S=d['substitution'];De=d['deletion'];In=d['insertion']
n,m=len(a),len(b);INF=10**9
f=[[INF]*(m+1) for _ in range(n+1)]
f[n][m]=0
for i in range(n,-1,-1):
    for j in range(m,-1,-1):
        if i==n and j==m: continue
        v=INF
        if i<n: v=min(v,De[a[i]]+f[i+1][j])
        if j<m: v=min(v,In[b[j]]+f[i][j+1])
        if i<n and j<m: v=min(v,S[a[i]][b[j]]+f[i+1][j+1])
        f[i][j]=v
i=j=0;ops=''
while i<n or j<m:
    if i<n and f[i][j]==De[a[i]]+f[i+1][j]: ops+='D';i+=1
    elif j<m and f[i][j]==In[b[j]]+f[i][j+1]: ops+='I';j+=1
    else: ops+='M';i+=1;j+=1
ans='%d|%s'%(f[0][0],ops);print(ans);open('ans/9.txt','w').write(ans)
