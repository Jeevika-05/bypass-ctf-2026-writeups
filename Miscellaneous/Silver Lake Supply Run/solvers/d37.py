# Alternating slope route: grid DP over (last move, run length <= 2)
from functools import lru_cache
def solve(rec):
    g = rec["data"]["grid"]; R, C = len(g), len(g[0])
    @lru_cache(None)
    def f(r, c, last, run):
        if (r, c) == (R - 1, C - 1): return (g[r][c], 1)
        opts = []
        for m, (x, y) in enumerate(((r + 1, c), (r, c + 1))):
            k = run + 1 if m == last else 1
            if x < R and y < C and k <= 2:
                v, n = f(x, y, m, k)
                if n: opts.append((v + g[r][c], n))
        if not opts: return (-10**9, 0)
        best = max(v for v, _ in opts)
        return (best, sum(n for v, n in opts if v == best))
    return list(f(0, 0, -1, 0))
