"""L19: minimum-cost hitting set over 9 contacts; tie -> smallest mask."""


def solve(puzzle):
    d = puzzle["data"]
    n = len(d["costs"])
    best = None
    for mask in range(1 << n):
        if all(any(mask >> i & 1 for i in g) for g in d["groups"]):
            key = (sum(d["costs"][i] for i in range(n) if mask >> i & 1), mask)
            if best is None or key < best:
                best = key
    return list(best)
