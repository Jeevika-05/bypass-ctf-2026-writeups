"""L01: recover each gate's type from noisy truth-table traces (majority agreement per node)."""
GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    d = puzzle["data"]
    n_in, wires, trace = d["input_count"], d["wires"], d["trace"]
    out = []
    for i, (a, b) in enumerate(wires):
        score = {g: sum(f(r[a], r[b]) == r[n_in + i] for r in trace) for g, f in GATES.items()}
        best = sorted(score.items(), key=lambda kv: -kv[1])
        assert best[0][1] > best[1][1], (i, score)
        out.append(best[0][0])
    return out
