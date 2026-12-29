# Balanced cargo partitions: DP with (cost, ends) ordering
from functools import lru_cache
def solve(rec):
    v = rec["data"]["values"]; K = rec["data"]["k"]; n = len(v)
    @lru_cache(None)
    def f(i, k):
        if k == 0: return (0, ()) if i == n else (10**12, ())
        best = (10**12, ())
        for j in range(i + 1, n + 1):
            c, ends = f(j, k - 1)
            best = min(best, (c + sum(v[i:j]) ** 2, (j,) + ends))
        return best
    c, ends = f(0, K)
    return [c, list(ends)]
