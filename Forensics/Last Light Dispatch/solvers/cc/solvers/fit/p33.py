"""L33: parity constraints bit a XOR bit b == v; list all satisfying masks (empty when contradictory)."""


def solve(puzzle):
    d = puzzle["data"]
    return [m for m in range(1 << d["variables"])
            if all(((m >> a) & 1) ^ ((m >> b) & 1) == v for a, b, v in d["constraints"])]
