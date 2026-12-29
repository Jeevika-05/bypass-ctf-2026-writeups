"""Note 3: register signed-permutation + translation point clouds by vote counting."""
from collections import Counter
from itertools import permutations, product


def solve(page):
    j = page["evidence"][0]["json"]
    G = j["global"]
    scans = j["scans"]
    if isinstance(scans, dict):
        scans = [{"id": k, "points": v} for k, v in scans.items()]
    out = []
    for s in sorted(scans, key=lambda s: s["id"]):
        hits = []
        for perm in permutations(range(3)):
            for sign in product((1, -1), repeat=3):
                votes = Counter()
                for q in s["points"]:
                    r = [sign[i]*q[perm[i]] for i in range(3)]
                    for g in G:
                        votes[(g[0]-r[0], g[1]-r[1], g[2]-r[2])] += 1
                for t, c in votes.items():
                    if c >= 21:
                        hits.append(list(perm) + list(sign) + list(t))
        assert len(hits) == 1, (s["id"], hits)
        out.append("%s:%s" % (s["id"], ",".join(map(str, hits[0]))))
    return ";".join(out)
