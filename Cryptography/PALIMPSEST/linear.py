#!/usr/bin/env python3
"""Is the top wheel (or any single trigger) an affine function of the state modulo 2, 5, 13?"""
from dataset import *


def solve(rows, m):
    rows = [list(r) for r in rows]
    n = len(rows[0]) - 1
    r = 0
    for c in range(n):
        piv = next((i for i in range(r, len(rows)) if rows[i][c] % m), None)
        if piv is None:
            continue
        rows[r], rows[piv] = rows[piv], rows[r]
        inv = pow(rows[r][c], -1, m)
        rows[r] = [x * inv % m for x in rows[r]]
        for i in range(len(rows)):
            if i != r and rows[i][c] % m:
                f = rows[i][c]
                rows[i] = [(a - f * b) % m for a, b in zip(rows[i], rows[r])]
        r += 1
    return all(row[-1] % m == 0 for row in rows[r:]), r


data = short()
tops = []
for _, win, d, pt in data:
    st = [w for w in range(10) if d[w]]
    tops.append(next(w for w in st if PAR[w] < 0 or not d[PAR[w]]))
for name, f in [('win', lambda w, p: w), ('eng', lambda w, p: [int(w[i] in ENG[i]) for i in range(10)]),
                ('eng1', lambda w, p: [int((w[i] + 1) % 26 in ENG[i]) for i in range(10)]),
                ('win+eng', lambda w, p: w + [int(w[i] in ENG[i]) for i in range(10)]),
                ('win+pt', lambda w, p: w + [p])]:
    for m in (2, 5, 13):
        ok, rank = solve([list(f(win, pt)) + [1, t] for (_, win, d, pt), t in zip(data, tops)], m)
        print(name, 'mod', m, 'consistent' if ok else 'no', 'rank', rank, 'of', len(data))
