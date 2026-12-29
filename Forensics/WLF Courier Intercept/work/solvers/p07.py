import json
d=json.load(open('page07.json'))['evidence'][0]['json']
T=d['transition_cost'];E=d['emission_cost'];S=d['states'];obs=d['observations'];n=len(obs);K=len(S)
INF=10**9
# suf[i][j]: min cost of states i..n-1 given state at i-1 is j  (includes transition into i, emission i...), final must be terminal
suf=[[INF]*K for _ in range(n+1)]
for j in range(K): suf[n][j]=0 if j==d['terminal'] else INF
for i in range(n-1,-1,-1):
    for p in range(K):
        suf[i][p]=min(T[p][j]+E[j][obs[i]]+suf[i+1][j] for j in range(K))
opt=suf[0][d['start']]
path=[];p=d['start']
for i in range(n):
    for j in range(K):
        if T[p][j]+E[j][obs[i]]+suf[i+1][j]==suf[i][p]: path.append(j);p=j;break
assert p==d['terminal']
cost=T[d['start']][path[0]]+E[path[0]][obs[0]]+sum(T[path[i-1]][path[i]]+E[path[i]][obs[i]] for i in range(1,n))
assert cost==opt
ans='%d|%s'%(opt,''.join(S[j] for j in path)); print(ans); open('ans/7.txt','w').write(ans)
