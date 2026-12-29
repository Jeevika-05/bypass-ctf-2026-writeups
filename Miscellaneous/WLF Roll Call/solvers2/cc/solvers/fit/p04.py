"""L04: unknown order of 9 reversible gates; search orders consistent with calibration, invert the terminal vector."""
import itertools


def apply(g, s):
    name, a, b, c = g
    if name == "CNOT":
        s[c] ^= s[a]
    elif name == "TOFFOLI":
        s[c] ^= s[a] & s[b]
    elif name == "FREDKIN" and s[a]:
        s[b], s[c] = s[c], s[b]


def solve(puzzle):
    d = puzzle["data"]
    ops, probes = d["operations"], d["probes"]
    ins = set()
    n_ok = 0
    # depth-first over orders with pruning on the first probe is hard, so test full permutations with early exit
    for order in itertools.permutations(range(len(ops))):
        for x, y in probes:
            s = list(x)
            for k in order:
                apply(ops[k], s)
            if s != y:
                break
        else:
            n_ok += 1
            t = list(d["terminal"])
            # invert: terminal is an output; undo gates in reverse (each gate is an involution)
            for k in reversed(order):
                apply(ops[k], t)
            ins.add(tuple(t))
    assert n_ok and len(ins) == 1, (n_ok, ins)
    return list(ins.pop())
