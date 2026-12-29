"""L30: backbone of a 3-CNF: bits true in every model, bits false in every model, model count (enumerate 2^13)."""


def solve(puzzle):
    d = puzzle["data"]
    n, clauses = d["variables"], d["clauses"]
    models = [m for m in range(1 << n)
              if all(any(((m >> (abs(l) - 1)) & 1) == (1 if l > 0 else 0) for l in c) for c in clauses)]
    full = (1 << n) - 1
    all_true, all_false = full, full
    for m in models:
        all_true &= m
        all_false &= ~m & full
    return [all_true, all_false, len(models)]
