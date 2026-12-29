"""Solvers for record 29 puzzle types (needs numpy)."""
import collections
import itertools
import json
import random

import numpy as np


def relative_datum(header, files):
    control = json.loads(files["relative-control.json"])
    ranges = json.loads(files["beacon-ranges.json"])
    ties, need = control["ties"], control["genuine_per_pair"]
    orientations = [np.eye(3, dtype=int)[list(p)] * np.array(s)
                    for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)]
    known = {control["global_frame"]: (1, np.eye(3, dtype=int), np.zeros(3, dtype=int))}

    def apply(t, v):
        scale, matrix, offset = t
        return scale * matrix.dot(v) + offset

    while len(known) < len(control["frames"]):
        for frame in control["frames"]:
            if frame in known:
                continue
            links = [(np.array(t["a_local"]), apply(known[t["b"]], t["b_local"])) for t in ties
                     if t["a"] == frame and t["b"] in known]
            links += [(np.array(t["b_local"]), apply(known[t["a"]], t["a_local"])) for t in ties
                      if t["b"] == frame and t["a"] in known]
            if not links:
                continue
            best = []
            for scale in control["scales"]:
                for matrix in orientations:
                    votes = collections.Counter(tuple(g - scale * matrix.dot(v)) for v, g in links)
                    offset, count = votes.most_common(1)[0]
                    best.append((count, scale, len(best), matrix, offset))
            best.sort(key=lambda b: -b[0])
            if best[0][0] >= need and best[0][0] > best[1][0]:
                known[frame] = (best[0][1], best[0][3], np.array(best[0][4]))
    bad_ties = sorted(t["id"] for t in ties
                      if any(apply(known[t["a"]], t["a_local"]) != apply(known[t["b"]], t["b_local"])))
    stations = [(s["id"], apply(known[s["frame"]], s["local"]), s["squared_range"]) for s in ranges["stations"]]
    low, high = ranges["bounds"]
    rng = random.Random(1)
    found = {}
    for _ in range(4000):
        (_, p0, r0), *others = rng.sample(stations, 4)
        matrix = np.array([2 * (p - p0) for _, p, _ in others], float)
        rhs = np.array([r0 - r + p.dot(p) - p0.dot(p0) for _, p, r in others], float)
        if abs(np.linalg.det(matrix)) < 1:
            continue
        beacon = np.rint(np.linalg.solve(matrix, rhs)).astype(int)
        good = [(beacon - p).dot(beacon - p) == r for _, p, r in stations]
        if sum(good) >= ranges["genuine_ranges"] and all(low <= v <= high for v in beacon):
            found[tuple(beacon)] = sorted(s[0] for s, ok in zip(stations, good) if not ok)
    assert len(found) == 1, list(found)
    beacon, bad_ranges = next(iter(found.items()))
    return "%s|%s|%s" % (",".join(map(str, beacon)), ",".join(bad_ties), ",".join(bad_ranges))


def network_projection(header, files):
    d = json.loads(files["network.json"])
    nodes, calibration, tests = d["nodes"], d["label_calibration"], d["probe_tests"]
    n, faults = len(nodes), d["max_corrupt_per_channel"]
    exported_to_canonical = []
    for k in range(n):
        votes = [sum(out[k] == canon[i] for canon, out in calibration) for i in range(n)]
        assert max(votes) >= len(calibration) - 2
        exported_to_canonical.append(votes.index(max(votes)))
    assert sorted(exported_to_canonical) == list(range(n))
    probes = np.array([t["probe"] for t in tests])
    rng = random.Random(1)
    adjacency = np.zeros((n, n), int)
    for k in range(n):
        measured = np.array([t["measured"][k] for t in tests])
        for _ in range(3000):
            pick = rng.sample(range(len(tests)), n)
            solution = np.linalg.lstsq(probes[pick].astype(float), measured[pick].astype(float), rcond=None)[0]
            row = np.rint(solution).astype(int)
            if set(row) <= {0, 1} and (probes @ row != measured).sum() <= faults:
                adjacency[exported_to_canonical[k]] = row
                break
        else:
            raise ValueError("channel %d" % k)
    assert (adjacency == adjacency.T).all() and not adjacency.diagonal().any()
    edges = sorted("%s>%s" % (nodes[i], nodes[j]) for i in range(n) for j in range(i + 1, n) if adjacency[i, j])
    return ",".join(edges) + "|" + ",".join(map(str, exported_to_canonical))


SOLVERS = {"Relative Datum": relative_datum, "Network Projection": network_projection}
