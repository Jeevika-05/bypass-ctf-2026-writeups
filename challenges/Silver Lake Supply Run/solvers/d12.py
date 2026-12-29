# Secure perimeter: brute force balanced min cut
from itertools import combinations
def solve(rec):
    d = rec["data"]; E = d["edges"]; A0 = set(d["side_a"]); B0 = set(d["side_b"])
    free = [i for i in range(16) if i not in A0 | B0]; best = None
    for S in combinations(free, 8 - len(A0)):
        A = A0 | set(S)
        c = sum(w for u, v, w in E if (u in A) != (v in A))
        key = (c, sorted(A))
        if best is None or key < best: best = key
    return list(best)
