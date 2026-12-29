# Alternating departures: bitmask DP over (done set, last class)
from functools import lru_cache
def solve(rec):
    d = rec["data"]; cl = d["classes"]; n = len(cl); pre = [0] * n
    for u, v in d["precedence"]: pre[v] |= 1 << u
    @lru_cache(None)
    def f(m, last):
        if m == (1 << n) - 1: return 1
        return sum(f(m | 1 << i, cl[i]) for i in range(n)
                   if not m >> i & 1 and pre[i] & m == pre[i] and cl[i] != last) % 1000000007
    return f(0, None)
