"""L03: unknown AND/OR/XOR/XNOR labels on 7 nodes; brute-force all labelings against the probes."""
import itertools
OPS = {"AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b, "XNOR": lambda a, b: 1 - (a ^ b)}


def solve(puzzle):
    d = puzzle["data"]
    n_in, edges, taps, fixed = d["input_count"], d["edges"], d["taps"], dict((k, v) for k, v in d["fixed"])
    free = [k for k in range(len(edges)) if k not in fixed]
    found = []
    for combo in itertools.product(OPS, repeat=len(free)):
        ops = dict(fixed); ops.update(zip(free, combo))
        ok = True
        for x, y in d["probes"]:
            w = list(x)
            for k, (a, b) in enumerate(edges):
                w.append(OPS[ops[k]](w[a], w[b]))
            if [w[t] for t in taps] != y:
                ok = False
                break
        if ok:
            found.append([ops[k] for k in range(len(edges))])
    assert len(found) == 1, found
    return found[0]
