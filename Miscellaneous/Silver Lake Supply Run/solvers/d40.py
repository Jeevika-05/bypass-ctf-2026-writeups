# Quota-constrained assignment: bitmask DP with per-group same-group counts
from functools import lru_cache
def solve(rec):
    d = rec["data"]; C = d["cost"]; g = d["group"]; q = d["quotas"]; n = len(C)
    @lru_cache(None)
    def f(i, used, cnt):
        if i == n: return (0, ()) if list(cnt) == q else (10**9, ())
        best = (10**9, ())
        for j in range(n):
            if used >> j & 1: continue
            new = list(cnt)
            if g[i] == g[j]:
                new[g[i]] += 1
                if new[g[i]] > q[g[i]]: continue
            c, v = f(i + 1, used | 1 << j, tuple(new))
            if c < 10**9: best = min(best, (c + C[i][j], (j,) + v))
        return best
    c, v = f(0, 0, (0,) * len(q))
    return [c, list(v)]
