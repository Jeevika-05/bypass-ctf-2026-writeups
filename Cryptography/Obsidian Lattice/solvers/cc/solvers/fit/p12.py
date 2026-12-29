"""L12: undo a comparator network from its swap record, then replay it forward to validate."""


def solve(puzzle):
    d = puzzle["data"]
    comps, bits, cells = d["comparators"], d["swap_bits"], list(d["terminal"])
    assert len(bits) == len(comps)
    for (a, b), s in zip(reversed(comps), reversed(bits)):
        if s == "1":
            cells[a], cells[b] = cells[b], cells[a]
    initial = list(cells)
    out = []
    for a, b in comps:
        sw = cells[a] > cells[b]
        out.append("1" if sw else "0")
        if sw:
            cells[a], cells[b] = cells[b], cells[a]
    assert "".join(out) == bits and cells == d["terminal"]
    return initial
