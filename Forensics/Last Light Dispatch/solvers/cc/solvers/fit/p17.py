"""L17: integer affine accumulators from calibration rows with sparse off-by-one cells (random exact subsets)."""
import random
from fractions import Fraction


def solve_exact(rows, rhs):
    n = len(rows[0])
    m = [[Fraction(v) for v in r] + [Fraction(y)] for r, y in zip(rows, rhs)]
    for c in range(n):
        piv = next((i for i in range(c, len(m)) if m[i][c]), None)
        if piv is None:
            return None
        m[c], m[piv] = m[piv], m[c]
        m[c] = [v / m[c][c] for v in m[c]]
        for i in range(len(m)):
            if i != c and m[i][c]:
                f = m[i][c]
                m[i] = [a - f * b for a, b in zip(m[i], m[c])]
    return [m[i][n] for i in range(n)]


def solve(puzzle):
    d = puzzle["data"]
    n = d["inputs"]
    cal = d["calibration"]
    rows = [x + [1] for x, _ in cal]
    rng = random.Random(7)
    result, errors = [], 0
    for j in range(len(cal[0][1])):
        ys = [y[j] for _, y in cal]
        best = None
        for _ in range(3000):
            idx = rng.sample(range(len(rows)), n + 1)
            sol = solve_exact([rows[i] for i in idx], [ys[i] for i in idx])
            if sol is None or any(v.denominator != 1 for v in sol):
                continue
            w = [int(v) for v in sol]
            res = [ys[i] - sum(a * b for a, b in zip(w, rows[i])) for i in range(len(rows))]
            if all(abs(r) <= 1 for r in res):
                bad = sum(r != 0 for r in res)
                if best is None or bad < best[0]:
                    best = (bad, w)
                if bad <= 3:
                    break
        assert best, j
        errors += best[0]
        result.append(best[1])
    assert errors == 12, errors
    return result
