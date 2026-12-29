#!/usr/bin/env python3
"""Note 4: 0..3 grid with exactly 7 faulty projection readings, solved as a MILP."""
import json, numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
d = json.load(open('work/page04.txt'))
p = d['evidence'][0]['json']
W, H, ms = p['width'], p['height'], p['measurements']
n, k = W * H, len(ms)
F = p['faults']

def solve(extra):
    A, lo, hi = [], [], []
    def add(row, l, u): A.append(row); lo.append(l); hi.append(u)
    for r in range(H):
        row = np.zeros(n + k); row[r*W:(r+1)*W] = 1
        add(row, p['row_totals'][r], p['row_totals'][r])
    for c in range(W):
        row = np.zeros(n + k); row[c:n:W] = 1
        add(row, p['column_totals'][c], p['column_totals'][c])
    for i, m in enumerate(ms):
        big = 3 * sum(map(abs, m['mask'])) + abs(m['reading']) + 1
        row = np.zeros(n + k); row[:n] = m['mask']; row[n+i] = -big
        add(row, -np.inf, m['reading'])
        row = np.zeros(n + k); row[:n] = m['mask']; row[n+i] = big
        add(row, m['reading'], np.inf)
    row = np.zeros(n + k); row[n:] = 1
    add(row, 0, F)
    for row, l, u in extra: add(row, l, u)
    res = milp(np.zeros(n + k), constraints=LinearConstraint(np.array(A), lo, hi),
               integrality=np.ones(n + k), bounds=Bounds(0, [3]*n + [1]*k),
               options={'time_limit': 500})
    print(res.message)
    return None if res.x is None else np.rint(res.x[:n]).astype(int)

g = solve([])
bad = [m['id'] for m in ms if int(np.dot(m['mask'], g)) != m['reading']]
print(''.join(map(str, g)), bad, len(bad))
assert len(bad) == F
ans = ''.join(map(str, g)) + '|' + ','.join(sorted(bad))
print(ans)
open('work/answer04.txt', 'w').write(ans)
