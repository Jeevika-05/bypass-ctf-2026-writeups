"""Batch 8: hidden graph from noisy neighbour-sum probes and a slot-seating puzzle."""
import collections, itertools, random
import numpy as np


def network(case):
    j = case["observations"][0]["json"]
    nodes = j["nodes"]
    n = len(nodes)
    # export permutation: measured slot s shows canonical vertex perm[s]; calibration values are all distinct
    votes = [collections.Counter() for _ in range(n)]
    for probe, measured in j["label_calibration"]:
        idx = {v: i for i, v in enumerate(probe)}
        for s, v in enumerate(measured):
            votes[s][idx.get(v)] += 1
    perm = [v.most_common(1)[0][0] for v in votes]
    assert sorted(perm) == list(range(n)), perm
    X = np.array([t["probe"] for t in j["probe_tests"]], float)
    Y = np.array([t["measured"] for t in j["probe_tests"]], float)
    rng = random.Random(5)
    A = np.zeros((n, n), int)
    for s in range(n):
        v = perm[s]
        for _ in range(20000):
            idx = rng.sample(range(len(X)), n)
            try:
                sol = np.linalg.solve(X[idx], Y[idx, s])
            except np.linalg.LinAlgError:
                continue
            r = np.rint(sol)
            if np.abs(sol - r).max() > 1e-6 or not set(r.astype(int)) <= {0, 1} or r[v]:
                continue
            if (np.rint(X @ r) != Y[:, s]).sum() <= j["max_corrupt_per_channel"]:
                A[v] = r.astype(int)
                break
        else:
            raise ValueError("no row for vertex %d" % v)
    assert (A == A.T).all(), "adjacency not symmetric"
    edges = sorted("%s>%s" % (nodes[a], nodes[b]) for a in range(n) for b in range(a + 1, n) if A[a][b])
    return "%s|%s" % (",".join(edges), ",".join(map(str, perm)))


def seating(case):
    j = case["observations"][0]["json"]
    names = j["names"]
    cons = j["constraints"]
    sols = []

    def ok(c, sa, sb, strict):
        d = abs(sa - sb)
        k, v = c["kind"], c["value"]
        if k == "distance":
            return d == v
        if k == "before":
            return sa < sb
        if k == "parity":
            return d % 2 == v
        return d >= v if not strict else d == v
    for strict in (False, True):
        sols = []
        for perm in itertools.permutations(range(10)):
            pos = dict(zip(names, perm))
            if all(ok(c, pos[c["a"]], pos[c["b"]], strict) for c in cons):
                sols.append(perm)
                if len(sols) > 1:
                    break
        if len(sols) == 1:
            break
    assert len(sols) == 1, len(sols)
    slot = {s: n for n, s in zip(names, sols[0])}
    return ",".join(slot[s] for s in range(10))


SOLVERS = [network, seating]
