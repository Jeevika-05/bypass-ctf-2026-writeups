# Marked bridge repair: brute force spanning trees with exactly k red edges
from itertools import combinations
def solve(rec):
    E = rec["data"]["edges"]; k = rec["data"]["red_required"]
    n = 1 + max(max(e[0], e[1]) for e in E); best = None
    for S in combinations(range(len(E)), n - 1):
        if sum(E[i][3] for i in S) != k: continue
        cost = sum(E[i][2] for i in S)
        if best and cost >= best[0]: continue
        p = list(range(n))
        def find(x):
            while p[x] != x: p[x] = p[p[x]]; x = p[x]
            return x
        for i in S:
            a, b = find(E[i][0]), find(E[i][1])
            if a == b: break
            p[a] = b
        else: best = (cost, list(S))
    return list(best)
