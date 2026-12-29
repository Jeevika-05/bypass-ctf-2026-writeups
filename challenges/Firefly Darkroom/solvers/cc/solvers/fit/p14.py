"""L14: monotone synchronous network; least/greatest fixed points by iteration from all-0 / all-1 (pins applied)."""


def solve(puzzle):
    d = puzzle["data"]
    ins, ops, pins = d["inputs"], d["operations"], dict((i, v) for i, v in d["pinned"])
    n = len(ins)

    def step(s):
        t = []
        for i in range(n):
            if i in pins:
                t.append(pins[i])
                continue
            vals = [s[j] for j in ins[i]]
            t.append(int(all(vals)) if ops[i] == "AND" else int(any(vals)))
        return t

    def iterate(s):
        while True:
            t = step(s)
            if t == s:
                return s
            s = t
    lo = iterate([pins.get(i, 0) for i in range(n)])
    hi = iterate([pins.get(i, 1) for i in range(n)])
    assert step(lo) == lo and step(hi) == hi
    return [lo, hi]
