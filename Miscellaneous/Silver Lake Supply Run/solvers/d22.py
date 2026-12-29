# Resource allocations: 2D multiple-choice knapsack
from functools import lru_cache
def solve(rec):
    d = rec["data"]; C = d["choices"]
    @lru_cache(None)
    def f(i, m, s):  # (-benefit, choice vector)
        if i == len(C): return (0, ())
        best = (10**9, ())
        for k, (a, b, v) in enumerate(C[i]):
            if a <= m and b <= s:
                c, vec = f(i + 1, m - a, s - b)
                best = min(best, (c - v, (k,) + vec))
        return best
    c, vec = f(0, d["material_budget"], d["staff_budget"])
    return [-c, list(vec)]
