"""L02: find each gate's two input indices (known op) from probe vectors with one bad output bit each."""
import itertools

GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    d = puzzle["data"]
    obs = d["observations"]
    result = []
    bad_per_probe = [0] * len(obs)
    for g, op in enumerate(d["operations"]):
        scored = []
        for i, j in itertools.combinations(range(d["inputs"]), 2):
            wrong = [k for k, (x, y) in enumerate(obs) if GATES[op](x[i], x[j]) != y[g]]
            scored.append((len(wrong), (i, j), wrong))
        scored.sort()
        assert scored[0][0] < scored[1][0], (g, scored[:3])
        for k in scored[0][2]:
            bad_per_probe[k] += 1
        result.append(list(scored[0][1]))
    assert max(bad_per_probe) <= 1, bad_per_probe
    return result
