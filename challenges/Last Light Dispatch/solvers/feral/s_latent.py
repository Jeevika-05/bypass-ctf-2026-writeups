def solve(d):
    T=d['transition_cost']; E=d['emission_cost']; obs=d['observations']; S=d['states']; n=len(S)
    N=len(obs); INF=10**18
    # B[t][i]: best cost of observations t.. given previous state i
    B=[[INF]*n for _ in range(N+1)]
    B[N]=[0 if i==d['terminal'] else INF for i in range(n)]
    for t in range(N-1,-1,-1):
        B[t]=[min(T[i][j]+E[j][obs[t]]+B[t+1][j] for j in range(n)) for i in range(n)]
    s=d['start']; path=''
    for t in range(N):
        s=min(range(n),key=lambda j:(T[s][j]+E[j][obs[t]]+B[t+1][j],S[j])); path+=S[s]
    return '%d|%s'%(B[0][d['start']],path)
