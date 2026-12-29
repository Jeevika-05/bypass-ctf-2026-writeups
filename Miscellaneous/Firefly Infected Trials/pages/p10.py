"""L10: ternary gate bank. Score each op per gate on the observed wires, refine on simulated wires, check 10 false cells."""
OPS = {
    "MIN": lambda a, b: min(a, b), "MAX": lambda a, b: max(a, b), "ADD3": lambda a, b: (a + b) % 3,
    "MUL3": lambda a, b: a * b % 3, "SUB3": lambda a, b: (a - b) % 3, "EQ": lambda a, b: int(a == b),
}


def simulate(x, edges, labels):
    w = list(x)
    for (a, b), l in zip(edges, labels):
        w.append(OPS[l](w[a], w[b]))
    return w[len(x):]


def solve(puzzle):
    d = puzzle["data"]
    n, edges, probes = d["inputs"], d["edges"], d["probes"]
    labels = []
    for k, (a, b) in enumerate(edges):
        score = {}
        for name, f in OPS.items():
            score[name] = sum(f((x + y)[a], (x + y)[b]) == y[k] for x, y in probes)
        labels.append(max(score, key=score.get))
    for _ in range(5):  # refine with simulated (true) upstream wires
        sims = [simulate(x, edges, labels) for x, _ in probes]
        new = []
        for k, (a, b) in enumerate(edges):
            score = {name: sum(f((x + s)[a], (x + s)[b]) == y[k] for (x, y), s in zip(probes, sims))
                     for name, f in OPS.items()}
            top = max(score.values())
            cands = [nm for nm, v in score.items() if v == top]
            new.append(labels[k] if labels[k] in cands else cands[0])
        if new == labels:
            break
        labels = new
    wrong = sum(s != y[k] for (x, y), s in zip(probes, [simulate(x, edges, labels) for x, _ in probes]) for k in range(len(edges)) if s[k] != y[k]) if False else \
        sum(a != b for (x, y) in probes for a, b in zip(simulate(x, edges, labels), y))
    assert wrong == 10, wrong
    return labels
