"""L26: per-variable sensitivity count of a GF(2) polynomial (XOR of AND-monomials) over all 2^n assignments."""


def solve(puzzle):
    d = puzzle["data"]
    n, masks = d["variables"], d["monomial_masks"]
    f = [sum((x & m) == m for m in masks) & 1 for x in range(1 << n)]
    return [sum(f[x] != f[x ^ (1 << i)] for x in range(1 << n)) for i in range(n)]
