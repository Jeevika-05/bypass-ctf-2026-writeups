"""Solvers for record 25 puzzle types (needs numpy and scipy)."""
import json
import random
from fractions import Fraction

import numpy as np
from scipy.optimize import LinearConstraint, milp


def fraction_solve(rows):
    rows = [list(r) for r in rows]
    n = len(rows[0]) - 1
    for c in range(n):
        piv = next((r for r in range(c, len(rows)) if rows[r][c]), None)
        if piv is None:
            return None
        rows[c], rows[piv] = rows[piv], rows[c]
        rows[c] = [v / rows[c][c] for v in rows[c]]
        for r in range(len(rows)):
            if r != c and rows[r][c]:
                f = rows[r][c]
                rows[r] = [a - f * b for a, b in zip(rows[r], rows[c])]
    return [rows[i][n] for i in range(n)]


def perspective_survey(header, files):
    d = json.loads(files["observations.json"])
    control = [(x, y, Fraction(u), Fraction(v)) for x, y, u, v in d["control"]]

    def project(h, x, y):
        a, b, c, e, f, g, p, q = h
        den = p * x + q * y + 101
        return ((a * x + b * y + c) / den, (e * x + f * y + g) / den) if den else None

    rng = random.Random(1)
    for _ in range(3000):
        rows = []
        for x, y, u, v in rng.sample(control, 4):
            rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, 101 * u])
            rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, 101 * v])
        h = fraction_solve([[Fraction(t) for t in r] for r in rows])
        if h and sum(project(h, x, y) == (u, v) for x, y, u, v in control) >= len(control) - 5:
            break
    else:
        raise ValueError("no homography")
    photo = tuple(Fraction(v) for v in d["photograph"])
    found = [(x, y) for x in range(1, 12) for y in range(1, 12) if project(h, x, y) == photo]
    assert len(found) == 1, found
    return "%d,%d" % found[0]


def projection_calc(header, files):
    d = json.loads(files["projection.json"])
    cells = d["width"] * d["height"]
    top, meas, faults = d["max_cell"], d["measurements"], d["faults"]
    total = cells + len(meas)  # cell values, then one "damaged" flag per reading
    rows, low, high = [], [], []

    def add(row, lo, hi):
        rows.append(row)
        low.append(lo)
        high.append(hi)

    for r, t in enumerate(d["row_totals"]):
        row = np.zeros(total)
        row[r * d["width"]:(r + 1) * d["width"]] = 1
        add(row, t, t)
    for c, t in enumerate(d["column_totals"]):
        row = np.zeros(total)
        row[c:cells:d["width"]] = 1
        add(row, t, t)
    for k, m in enumerate(meas):
        big = sum(abs(v) for v in m["mask"]) * top + abs(m["reading"])
        for sign in (1, -1):
            row = np.zeros(total)
            row[:cells] = np.array(m["mask"]) * sign
            row[cells + k] = -big
            add(row, -np.inf, sign * m["reading"])
    row = np.zeros(total)
    row[cells:] = 1
    add(row, 0, faults)
    result = milp(np.zeros(total), integrality=np.ones(total),
                  bounds=(np.zeros(total), np.array([top] * cells + [1] * len(meas))),
                  constraints=LinearConstraint(np.array(rows), low, high), options={"time_limit": 300})
    assert result.success, result.message
    grid = [int(round(v)) for v in result.x[:cells]]
    bad = sorted(m["id"] for m in meas if sum(a * b for a, b in zip(m["mask"], grid)) != m["reading"])
    assert len(bad) == faults, len(bad)
    return "".join(map(str, grid)) + "|" + ",".join(bad)


SOLVERS = {"Perspective Survey": perspective_survey, "Projection Calc": projection_calc}
