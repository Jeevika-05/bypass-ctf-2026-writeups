#!/usr/bin/env python3
"""Note 19: CYK for the cheapest, then lexicographically smallest, parse tree."""
import json
d = json.load(open('work/page19.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
S, t = o['symbols'], o['terminals']
n = len(t)
best = {(i, 1, s): (o['leaf_costs'][s][t[i]], f'{s}({t[i]})') for i in range(n) for s in S}
for L in range(2, n+1):
    for i in range(n-L+1):
        for k in range(1, L):
            for p, l, r, c in o['rules']:
                a, b = best.get((i, k, l)), best.get((i+k, L-k, r))
                if a and b:
                    cand = (a[0] + b[0] + c, f'{p}({a[1]},{b[1]})')
                    if (i, L, p) not in best or cand < best[i, L, p]:
                        best[i, L, p] = cand
cost, tree = best[0, n, o['root']]
ans = f'{cost}|{tree}'
print(ans)
open('work/answer19.txt', 'w').write(ans)
