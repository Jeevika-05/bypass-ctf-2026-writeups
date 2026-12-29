# Guard posts: brute force independent sets of size k
from itertools import combinations
def solve(rec):
    d = rec["data"]; par = d["parent"]; w = d["weights"]; best = None
    for S in combinations(range(len(w)), d["k"]):
        s = set(S)
        if any(i and par[i - 1] in s for i in S): continue
        key = (-sum(w[i] for i in S), sum(1 << i for i in S))
        if best is None or key < best: best = key
    return [-best[0], best[1]]
