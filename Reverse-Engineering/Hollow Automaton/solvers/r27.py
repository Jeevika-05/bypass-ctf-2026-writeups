from lib import *
def radix():
    j=load(27,1);B=j['bases']
    def dig(n):
        o=[]
        for b in B:o.append(n%b);n//=b
        return o
    D=[dig(n) for n,_ in j['probes']];n=len(B);perm=[]
    for i in range(n):
        c=[k for k in range(n) if all(e[i]==d[k] for (_,e),d in zip(j['probes'],D))];assert len(c)==1;perm.append(c[0])
    d=[0]*n
    for i,k in enumerate(perm):d[k]=j['target'][i]
    v=0;m=1
    for x,b in zip(d,B):v+=x*m;m*=b
    return chk(j,str(v))
def tour():
    j=load(27,2,'itinerary.json');C=j['costs'];n=len(C);need=[0]*n
    for a,b in j['precedence']:need[b]|=1<<a
    dp=[dict() for _ in range(1<<n)];dp[1][0]=(0,(0,))
    for m in range(1<<n):
        for u,(c,path) in dp[m].items():
            for v in range(n):
                if m>>v&1 or C[u][v] is None or need[v]&~m or (v==n-1 and m|1<<v!=(1<<n)-1):continue
                k=(c+C[u][v],path+(v,));d=dp[m|1<<v]
                if v not in d or k<d[v]:d[v]=k
    c,path=dp[-1][n-1];return '%d|%s'%(c,','.join(map(str,path)))
save(27,[radix(),tour()])
