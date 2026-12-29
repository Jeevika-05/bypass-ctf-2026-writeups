# Marked night tour: Held-Karp with marked-edge count, then smallest next node
from functools import lru_cache
def solve(rec):
    d = rec["data"]; n = d["nodes"]; K = d["marked"]; adj = [[] for _ in range(n)]
    for u, v, c, m in d["edges"]: adj[u].append((v, c, m))
    @lru_cache(None)
    def f(mask, u, k):
        res = 10**9
        for v, c, m in adj[u]:
            if m > k: continue
            if mask == (1 << n) - 1:
                if v == 0 and m == k: res = min(res, c)
            elif not mask >> v & 1:
                res = min(res, c + f(mask | 1 << v, v, k - m))
        return res
    best = f(1, 0, K); route = [0]; mask, u, k, left = 1, 0, K, best
    while len(route) < n:
        v, c, m = next((v, c, m) for v, c, m in sorted(adj[u])
                       if not mask >> v & 1 and m <= k and c + f(mask | 1 << v, v, k - m) == left)
        route.append(v); mask |= 1 << v; u = v; k -= m; left -= c
    return [best, route + [0]]
