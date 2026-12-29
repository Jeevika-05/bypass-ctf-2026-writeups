"""L05: two gates deviate from the nominal graph; the observations record every gate output."""
GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    d = puzzle["data"]
    n_in = d["input_count"]
    faulty = []
    for k, (a, b) in enumerate(d["edges"]):
        wire = n_in + k
        consistent = [g for g, f in GATES.items()
                      if all(f((x + y)[a], (x + y)[b]) == y[k] for x, y in d["observations"])]
        if d["nominal"][k] not in consistent:
            assert len(consistent) == 1, (k, consistent)
            faulty.append([k, consistent[0]])
    assert len(faulty) == 2, faulty
    return sorted(faulty)
