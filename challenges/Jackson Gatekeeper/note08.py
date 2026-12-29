#!/usr/bin/env python3
"""Note 8: min-cost 4-colouring, lexicographically smallest, exact branch and bound."""
import json
d = json.load(open('work/page08.txt'))
p = d['evidence'][0]['json']
C, n = p['costs'], len(p['costs'])
adj = [set() for _ in range(n)]
for a, b in p['edges']:
    adj[a].add(b); adj[b].add(a)
rest = [sum(min(C[j]) for j in range(i, n)) for i in range(n+1)]
best = [10**9, None]
cur = []
def rec(i, cost):
    if cost + rest[i] >= best[0]:
        return
    if i == n:
        best[0], best[1] = cost, cur[:]; return
    used = {cur[j] for j in adj[i] if j < i}
    for c in range(4):   # channel order => first optimum found is lexicographically smallest
        if c not in used:
            cur.append(c); rec(i+1, cost + C[i][c]); cur.pop()
rec(0, 0)
ans = f'{best[0]}|' + ''.join(map(str, best[1]))
print(ans)
open('work/answer08.txt', 'w').write(ans)
