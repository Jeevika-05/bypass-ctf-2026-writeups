"""L23: single stuck-flip faults; mask of wires differing from nominal (including the flipped wire), one per wire."""
GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    d = puzzle["data"]
    ins, edges, ops = d["inputs"], d["edges"], d["operations"]
    n = len(ins)

    def run(flip):
        w = list(ins)
        if flip is not None and flip < n:
            w[flip] ^= 1
        for k, (a, b) in enumerate(edges):
            v = GATES[ops[k]](w[a], w[b])
            w.append(v ^ 1 if flip == n + k else v)
        return w
    nom = run(None)
    return [sum((x != y) << i for i, (x, y) in enumerate(zip(run(f), nom))) for f in range(n + len(edges))]
