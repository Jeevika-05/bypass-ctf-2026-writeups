"""Note 4: match an observed plate to base landmarks (signed permutation, scale 2-5, shift)."""
from collections import Counter
from itertools import permutations, product


def solve(page):
    j = page["evidence"][0]["json"]
    base = j["base"]
    obs = [tuple(p[-2:]) for p in j["plate"]]
    hits = []
    for perm in permutations((0, 1)):
        for sign in product((1, -1), repeat=2):
            for s in range(2, 6):
                votes = Counter()
                for _, x, y in base:
                    q = (x, y)
                    r = (s*sign[0]*q[perm[0]], s*sign[1]*q[perm[1]])
                    for o in obs:
                        votes[(o[0]-r[0], o[1]-r[1])] += 1
                for t, c in votes.items():
                    if c >= 22:
                        ids = [n for n, x, y in base
                               if (s*sign[0]*(x, y)[perm[0]]+t[0], s*sign[1]*(x, y)[perm[1]]+t[1]) in set(obs)]
                        hits.append(sorted(ids))
    assert len(hits) == 1 and len(hits[0]) == 22, [len(h) for h in hits]
    return ",".join(hits[0])
