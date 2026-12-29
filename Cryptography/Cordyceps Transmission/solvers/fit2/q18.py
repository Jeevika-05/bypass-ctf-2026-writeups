"""Batch 18: minimum-weight polygon triangulation (interval DP, lexicographic tie-break) and balanced quota graph bisection (exhaustive)."""
import itertools
from functools import lru_cache


def polygon(case):
    j = case["observations"][0]["json"]
    n, W = j["vertices"], j["diagonal_cost"]

    def w(a, b):
        if b - a < 2 or (a == 0 and b == n - 1):
            return 0                      # boundary edge
        return W[a][b]
    memo = {}

    def best(i, k):
        """cheapest triangulation of polygon i..k (edge i-k closes it): (cost, sorted diagonals strictly inside)."""
        if k - i < 2:
            return (0, ())
        if (i, k) in memo:
            return memo[(i, k)]
        res = None
        for m in range(i + 1, k):
            c1, d1 = best(i, m)
            c2, d2 = best(m, k)
            diags = list(d1) + list(d2)
            cost = c1 + c2
            if m - i >= 2:
                diags.append((i, m)); cost += W[i][m]
            if k - m >= 2:
                diags.append((m, k)); cost += W[m][k]
            cand = (cost, tuple(sorted(diags)))
            if res is None or cand < res:
                res = cand
        memo[(i, k)] = res
        return res
    import sys
    sys.setrecursionlimit(10000)
    cost, diags = best(0, n - 1)
    assert len(diags) == n - 3
    return "%d|%s" % (cost, ",".join("%d-%d" % d for d in diags))


def bisect(case):
    j = case["observations"][0]["json"]
    n, h = j["vertices"], j["left_size"]
    best = None
    for rest in itertools.combinations(range(1, n), h - 1):
        left = (0,) + rest
        ls = set(left)
        if any(sum(v in ls for v in q["vertices"]) != q["left_count"] for q in j["quotas"]):
            continue
        cut = sum(wt for a, b, wt in j["edges"] if (a in ls) != (b in ls))
        key = (cut, left)
        if best is None or key < best:
            best = key
    return "%d|%s" % (best[0], ",".join(map(str, best[1])))


SOLVERS = [polygon, bisect]
