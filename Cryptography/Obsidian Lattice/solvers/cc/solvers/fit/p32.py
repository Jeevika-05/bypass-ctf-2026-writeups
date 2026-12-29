"""L32: threshold-majority cells; find the input mask minimising weighted output mismatches, ties -> smallest mask."""


def solve(puzzle):
    d = puzzle["data"]
    n = d["variables"]
    best = None
    for m in range(1 << n):
        cost = sum(w for g, t, w, o in zip(d["groups"], d["thresholds"], d["weights"], d["observed"])
                   if int(sum(m >> i & 1 for i in g) >= t) != o)
        if best is None or (cost, m) < best:
            best = (cost, m)
    return list(best)
