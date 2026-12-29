# Weekly supply inventory: backward DP, smallest order first gives lexicographic minimum
from functools import lru_cache
def solve(rec):
    d = rec["data"]; cap = d["capacity"]; n = len(d["demand"])
    @lru_cache(None)
    def f(w, s):
        if w == n: return (0, ()) if s == 0 else (10**9, ())
        best = (10**9, ())
        for q in range(d["limit"][w] + 1):
            left = s + q - d["demand"][w]
            if s + q > cap or left < 0: continue
            c, v = f(w + 1, left)
            c += q * d["unit_price"][w] + (d["setup"][w] if q else 0) + left * d["holding"][w]
            if c < best[0]: best = (c, (q,) + v)
        return best
    c, v = f(0, 0)
    return [c, list(v)]
