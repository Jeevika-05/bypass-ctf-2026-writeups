"""L11: each output = x[a] if x[c] else x[b]; pick the best (a,b,c) per output, require 12 false cells in total."""
import itertools


def solve(puzzle):
    d = puzzle["data"]
    n, probes = d["inputs"], d["probes"]
    outs = len(probes[0][1])
    res, total = [], 0
    for k in range(outs):
        scored = sorted((sum((x[a] if x[c] else x[b]) != y[k] for x, y in probes), (a, b, c))
                        for a, b, c in itertools.permutations(range(n), 3))
        assert scored[0][0] < scored[1][0], (k, scored[:3])
        total += scored[0][0]
        res.append(list(scored[0][1]))
    assert total == 12, total
    return res
