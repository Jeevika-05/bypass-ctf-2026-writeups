"""Note 16: robust affine calibration per frame, then robust multilateration."""
import hashlib, random
from fractions import Fraction
from itertools import combinations


def solve3(rows):
    A = [[Fraction(v) for v in r] for r in rows]
    for c in range(3):
        p = next((r for r in range(c, 3) if A[r][c]), None)
        if p is None:
            return None
        A[c], A[p] = A[p], A[c]
        A[c] = [v/A[c][c] for v in A[c]]
        for r in range(3):
            if r != c:
                A[r] = [a - A[r][c]*b for a, b in zip(A[r], A[c])]
    return [A[i][3] for i in range(3)]


def solve(page):
    j = page["evidence"][0]["json"]
    maps, false_cal = {}, []
    for f in sorted({c[1] for c in j["calibration"]}):
        rows = [c for c in j["calibration"] if c[1] == f]
        for tri in combinations(rows, 3):
            ax = solve3([(r[2], r[3], 1, r[4]) for r in tri])
            if not ax or any(v.denominator != 1 for v in ax):
                continue
            ay = solve3([(r[2], r[3], 1, r[5]) for r in tri])
            if any(v.denominator != 1 for v in ay):
                continue
            def g(x, y, ax=ax, ay=ay):
                return int(ax[0]*x + ax[1]*y + ax[2]), int(ay[0]*x + ay[1]*y + ay[2])
            bad = [r[0] for r in rows if g(r[2], r[3]) != (r[4], r[5])]
            if len(rows) - len(bad) == 13:
                maps[f] = g
                false_cal += bad
                break
    pts = [(r[0], maps[r[1]](r[2], r[3]), r[4]) for r in j["ranges"]]
    rng = random.Random(1)
    while True:
        a, b, c = rng.sample(pts, 3)
        eq = []
        for _, q, d in (b, c):
            u, v = 2*(q[0]-a[1][0]), 2*(q[1]-a[1][1])
            w = a[2] - d + q[0]**2 + q[1]**2 - a[1][0]**2 - a[1][1]**2
            eq.append((u, v, w))
        det = eq[0][0]*eq[1][1] - eq[0][1]*eq[1][0]
        if not det:
            continue
        x = Fraction(eq[0][2]*eq[1][1] - eq[0][1]*eq[1][2], det)
        y = Fraction(eq[0][0]*eq[1][2] - eq[0][2]*eq[1][0], det)
        if x.denominator != 1 or y.denominator != 1:
            continue
        x, y = int(x), int(y)
        bad = [i for i, q, d in pts if (q[0]-x)**2 + (q[1]-y)**2 != d]
        if len(pts) - len(bad) == 24:
            break
    answer = "%d,%d|%s|%s" % (x, y, ",".join(sorted(false_cal)), ",".join(sorted(bad)))
    assert hashlib.sha256(answer.encode()).hexdigest() == j["answer_sha256"]
    return answer
