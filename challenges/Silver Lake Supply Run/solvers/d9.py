# Crew assignment: bitmask DP with match count
from functools import lru_cache
def solve(rec):
    d = rec["data"]; S = d["scores"]; n = len(S); m = len(S[0])
    @lru_cache(None)
    def f(i, used, q):  # (-score, job tuple) minimal
        if i == n: return (0, ()) if q == d["quota"] else (10**9, ())
        best = (10**9, ())
        for j in range(m):
            if used >> j & 1 or S[i][j] is None: continue
            c, v = f(i + 1, used | 1 << j, q + (d["crew_group"][i] == d["job_type"][j]))
            if c < 10**9: best = min(best, (c - S[i][j], (j,) + v))
        return best
    c, v = f(0, 0, 0)
    return [-c, list(v)]
