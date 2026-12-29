"""Solvers for record 36 puzzle types."""
import collections
import itertools
import json


def phase_mesh(header, files):
    d = json.loads(files["phase-mesh.json"])
    p, nodes = d["modulus"], d["nodes"]
    anchor, value = d["anchor"]
    delta = {}
    for r in d["readings"]:
        delta[r["a"], r["b"]] = r["delta"]
        delta[r["b"], r["a"]] = -r["delta"] % p
    phase = {v: (value + delta[anchor, v]) % p if v != anchor else value for v in nodes}
    for _ in range(50):
        changed = False
        for v in nodes:
            if v == anchor:
                continue
            best = collections.Counter((phase[u] + delta[u, v]) % p for u in nodes if u != v).most_common(1)[0][0]
            changed |= best != phase[v]
            phase[v] = best
        if not changed:
            break
    bad = sorted(r["id"] for r in d["readings"] if (phase[r["b"]] - phase[r["a"]] - r["delta"]) % p)
    assert len(bad) == d["faults"], len(bad)
    return ",".join(str(phase[v]) for v in nodes) + "|" + ",".join(bad)


def anonymous_scans(header, files):
    d = json.loads(files["clouds.json"])
    want = int(d["matching_points"])
    out = []
    for scan in sorted(d["scans"], key=lambda s: s["id"]):
        found = []
        for axes in itertools.permutations(range(3)):
            for signs in itertools.product((1, -1), repeat=3):
                moved = [tuple(signs[i] * pt[axes[i]] for i in range(3)) for pt in scan["points"]]
                votes = collections.Counter((g[0] - m[0], g[1] - m[1], g[2] - m[2]) for g in d["global"] for m in moved)
                offset, count = votes.most_common(1)[0]
                if count >= want:
                    found.append((*axes, *signs, *offset))
        assert len(found) == 1, (scan["id"], found)
        out.append("%s:%s" % (scan["id"], ",".join(map(str, found[0]))))
    return ";".join(out)


SOLVERS = {"Phase Mesh": phase_mesh, "Anonymous Scans": anonymous_scans}
