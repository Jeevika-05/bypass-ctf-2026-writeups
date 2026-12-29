import json, sys
j = json.load(open(sys.argv[1]))['observations'][0]['json']
S = j['states']; n = len(S); T = j['transition_cost']; E = j['emission_cost']; obs = j['observations']
start, term = j['start'], j['terminal']; m = len(obs)
INF = 10**18
# suf[i][s] = min cost of observations i..m-1 given state at i is s (including emission i and transitions after), final = term
suf = [[INF] * n for _ in range(m + 1)]
for s in range(n): suf[m - 1][s] = E[s][obs[m - 1]] if s == term else INF
for i in range(m - 2, -1, -1):
    for s in range(n):
        suf[i][s] = E[s][obs[i]] + min(T[s][t] + suf[i + 1][t] for t in range(n))
best = min(T[start][s] + suf[0][s] for s in range(n))
path = []; prev = start; cost = 0
for i in range(m):
    cands = [s for s in range(n) if T[prev][s] + suf[i][s] == (best - cost)]
    s = min(cands); cost += T[prev][s] + E[s][obs[i]]; path.append(s); prev = s
assert cost == best and path[-1] == term
ans = f"{best}|{''.join(S[s] for s in path)}"; print(ans); open(sys.argv[2], 'w').write(ans)
