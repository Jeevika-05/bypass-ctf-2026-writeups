"""For each of the 48 axis maps, vote on the translation over all point pairs."""
import itertools
from collections import Counter


def solve(ev):
    j = ev["clouds.json"]
    G, need = j["global"], j["matching_points"]
    out = []
    for scan in sorted(j["scans"], key=lambda s: s["id"]):
        hits = []
        for axes in itertools.permutations(range(3)):
            for signs in itertools.product((1, -1), repeat=3):
                moved = [tuple(signs[i] * p[axes[i]] for i in range(3)) for p in scan["points"]]
                votes = Counter((g[0] - m[0], g[1] - m[1], g[2] - m[2]) for g in G for m in moved)
                t, c = votes.most_common(1)[0]
                if c >= need:
                    hits.append((axes, signs, t))
        assert len(hits) == 1, (scan["id"], len(hits))
        axes, signs, t = hits[0]
        out.append(scan["id"] + ":" + ",".join(map(str, axes + signs + t)))
    return ";".join(out)
