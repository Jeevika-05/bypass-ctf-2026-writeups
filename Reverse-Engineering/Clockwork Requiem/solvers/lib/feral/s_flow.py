def solve(d):
    n=d['nodes']; E=d['edges']; need=d['demand']
    # edges arrays with residual
    to=[];cap=[];cost=[];adj=[[] for _ in range(n)]
    for i,(id_,a,b,c,w) in enumerate(E):
        adj[a].append(len(to)); to.append(b);cap.append(c);cost.append(w)
        adj[b].append(len(to)); to.append(a);cap.append(0);cost.append(-w)
    flow=0; total=0; INF=float('inf')
    while flow<need:
        dist=[INF]*n; dist[0]=0; prev=[-1]*n; inq=[False]*n; q=[0]
        while q:
            u=q.pop(0); inq[u]=False
            for e in adj[u]:
                if cap[e]>0 and dist[u]+cost[e]<dist[to[e]]:
                    dist[to[e]]=dist[u]+cost[e]; prev[to[e]]=e
                    if not inq[to[e]]: inq[to[e]]=True; q.append(to[e])
        assert dist[n-1]<INF
        f=need-flow; v=n-1
        while v!=0: e=prev[v]; f=min(f,cap[e]); v=to[e^1]
        v=n-1
        while v!=0: e=prev[v]; cap[e]-=f; cap[e^1]+=f; v=to[e^1]
        flow+=f; total+=f*dist[n-1]
    out=[(E[i][0],cap[2*i+1]) for i in range(len(E)) if cap[2*i+1]>0]
    out.sort()
    return '%d|%s'%(total,','.join('%s:%d'%x for x in out))
