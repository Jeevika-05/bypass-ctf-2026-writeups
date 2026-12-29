# Circular delivery manifest: DP for every rotation, ties by start then group ends
from functools import lru_cache
def solve(rec):
    w = rec["data"]["weights"]; K = rec["data"]["groups"]; n = len(w); best = None
    for s in range(n):
        a = w[s:] + w[:s]
        @lru_cache(None)
        def f(i, k):
            if k == 0: return (0, ()) if i == n else (10**12, ())
            res = (10**12, ())
            for j in range(i + 1, n + 1):
                c, ends = f(j, k - 1)
                seg = a[i:j]
                res = min(res, (c + (sum(seg) - 30) ** 2 + 4 * (max(seg) - min(seg)), (j,) + ends))
            return res
        c, ends = f(0, K)
        key = (c, s, list(ends))
        if best is None or key < best: best = key
    return list(best)
