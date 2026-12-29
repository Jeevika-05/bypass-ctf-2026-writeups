"""Backtracking over the ten slots."""


def solve(ev):
    j = ev["seating.json"]
    names, cons = j["names"], j["constraints"]

    def ok(c, pos):
        if c["a"] not in pos or c["b"] not in pos:
            return True
        a, b, v, k = pos[c["a"]], pos[c["b"]], c["value"], c["kind"]
        d = abs(a - b)
        if k == "distance":
            return d == v
        if k == "before":
            return a < b  # value field is always 0 here
        if k == "parity":
            return d % 2 == v
        if k == "gap":
            return d >= v
        raise ValueError(k)

    found = []

    def go(pos, order):
        if len(order) == len(names):
            found.append(order)
            return
        for n in names:
            if n not in pos:
                pos[n] = len(order)
                if all(ok(c, pos) for c in cons if n in (c["a"], c["b"])):
                    go(pos, order + [n])
                del pos[n]

    go({}, [])
    assert len(found) == 1, len(found)
    return ",".join(found[0])
