"""L20: maximum-weight independent set (pairs cannot both be on); tie -> smallest mask."""


def solve(puzzle):
    d = puzzle["data"]
    n = len(d["weights"])
    pm = [(1 << a) | (1 << b) for a, b in d["pairs"]]
    best = None
    for mask in range(1 << n):
        if all(mask & p != p for p in pm):
            key = (-sum(d["weights"][i] for i in range(n) if mask >> i & 1), mask)
            if best is None or key < best:
                best = key
    return [-best[0], best[1]]
