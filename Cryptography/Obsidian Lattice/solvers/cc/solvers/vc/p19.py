"""Note 19: fit a homography exactly (rationals) despite false observations, then locate the photo."""
import hashlib, itertools
from fractions import Fraction as F


def solve_exact(rows):
    rows = [r[:] for r in rows]
    n = len(rows[0]) - 1
    for c in range(n):
        piv = next((i for i in range(c, len(rows)) if rows[i][c]), None)
        if piv is None:
            return None
        rows[c], rows[piv] = rows[piv], rows[c]
        rows[c] = [v / rows[c][c] for v in rows[c]]
        for i in range(len(rows)):
            if i != c and rows[i][c]:
                f = rows[i][c]
                rows[i] = [a - f * b for a, b in zip(rows[i], rows[c])]
    return [rows[i][n] for i in range(n)]


def apply(m, x, y):
    a, b, c, d, e, f, g, h = m
    w = g * x + h * y + 101
    return ((a * x + b * y + c) / w, (d * x + e * y + f) / w) if w else None


def solve(page):
    d = page["evidence"][0]["json"]
    points = [(x, y, F(u), F(v)) for x, y, u, v in d["control"]]
    for four in itertools.combinations(points, 4):
        rows = []
        for x, y, u, v in four:
            rows.append([F(x), F(y), F(1), F(0), F(0), F(0), -u * x, -u * y, 101 * u])
            rows.append([F(0), F(0), F(0), F(x), F(y), F(1), -v * x, -v * y, 101 * v])
        model = solve_exact(rows)
        if model and sum(apply(model, x, y) == (u, v) for x, y, u, v in points) >= len(points) - 5:
            break
    photo = tuple(F(s) for s in d["photograph"])
    hits = [(x, y) for x in range(1, 12) for y in range(1, 12) if apply(model, x, y) == photo]
    assert len(hits) == 1, hits
    text = "%d,%d" % hits[0]
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"]
    return text
