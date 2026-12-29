# Ration-budget frontier: brute force subsets
def solve(rec):
    d = rec["data"]; v, c, B = d["values"], d["costs"], d["budget"]; keys = []
    for m in range(1 << len(v)):
        cost = sum(c[i] for i in range(len(v)) if m >> i & 1)
        if cost <= B: keys.append((-sum(v[i] for i in range(len(v)) if m >> i & 1), cost))
    best = min(keys)
    return [-best[0], best[1], keys.count(best)]
