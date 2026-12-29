"""L27: match each (permuted) observed column to the smallest gate index with an identical simulated trace."""
GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    d = puzzle["data"]
    n, edges, ops, obs = d["inputs"], d["edges"], d["ops"], d["observations"]
    traces = [[] for _ in edges]
    for x, _ in obs:
        w = list(x)
        for k, (a, b) in enumerate(edges):
            w.append(GATES[ops[k]](w[a], w[b]))
            traces[k].append(w[-1])
    res = []
    for j in range(len(obs[0][1])):
        col = [y[j] for _, y in obs]
        res.append(min(k for k in range(len(edges)) if traces[k] == col))
    return res
