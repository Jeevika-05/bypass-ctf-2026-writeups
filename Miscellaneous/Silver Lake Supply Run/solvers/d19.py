# Fifteen-day watch: brute force all 5-subsets
from itertools import combinations
def solve(rec):
    I = rec["data"]["intervals"]; best = None
    for S in combinations(range(len(I)), 5):
        days = set()
        for i in S: days.update(range(I[i][0], I[i][1]))
        if days >= set(range(15)):
            key = (sum(I[i][2] for i in S), list(S))
            if best is None or key < best: best = key
    return list(best)
