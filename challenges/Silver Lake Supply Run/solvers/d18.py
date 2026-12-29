# Convoy grouping: find the minimum maximum, then choose the smallest feasible end each time
from functools import lru_cache
def solve(rec):
    d = rec["data"]; w, t, K = d["weights"], d["types"], d["groups"]; n = len(w)
    cost = lambda i, j: sum(w[i:j]) + 4 * len(set(t[i:j])) + max(w[i:j])
    @lru_cache(None)
    def f(i, k):
        if k == 0: return 0 if i == n else 10**9
        return min((max(cost(i, j), f(j, k - 1)) for j in range(i + 1, n + 1)), default=10**9)
    best = f(0, K); ends = []; i = 0
    for k in range(K, 0, -1):
        i = next(j for j in range(i + 1, n + 1) if cost(i, j) <= best and f(j, k - 1) <= best)
        ends.append(i)
    return [best, ends]
