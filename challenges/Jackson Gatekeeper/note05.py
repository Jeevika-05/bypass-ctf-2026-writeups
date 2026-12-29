#!/usr/bin/env python3
"""Note 5: recover export permutation, then each adjacency row from sparse-error equations."""
import json, numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
d = json.load(open('work/page05.txt'))
p = d['evidence'][0]['json']
n = p['nodes'].__len__()
C = np.array([c[0] for c in p['label_calibration']])
E = np.array([c[1] for c in p['label_calibration']])
perm = []
for slot in range(n):
    hits = [(int((C[:, j] == E[:, slot]).sum()), j) for j in range(n)]
    hits.sort(reverse=True)
    assert hits[0][0] >= len(C) - 2 > hits[1][0], hits[:2]
    perm.append(hits[0][1])
assert sorted(perm) == list(range(n))
P = np.array([t['probe'] for t in p['probe_tests']])
M = np.array([t['measured'] for t in p['probe_tests']])
k = len(P)
adj = np.zeros((n, n), int)
for slot, v in enumerate(perm):
    y = M[:, slot]
    big = np.abs(P).sum(1) + np.abs(y) + 1
    A = np.vstack([np.hstack([P, -np.diag(big)]), np.hstack([P, np.diag(big)]),
                   np.hstack([np.zeros(n), np.ones(k)])[None]])
    lo = np.concatenate([np.full(k, -np.inf), y, [0]])
    hi = np.concatenate([y, np.full(k, np.inf), [p['max_corrupt_per_channel']]])
    ub = np.ones(n + k); ub[v] = 0
    res = milp(np.concatenate([np.zeros(n), np.ones(k)]), constraints=LinearConstraint(A, lo, hi),
               integrality=np.ones(n + k), bounds=Bounds(0, ub), options={'time_limit': 120})
    assert res.x is not None, res.message
    adj[v] = np.rint(res.x[:n])
    print(v, 'errors', int((P @ adj[v] != y).sum()), flush=True)
assert (adj == adj.T).all(), np.argwhere(adj != adj.T)
edges = [f'V{i:02d}>V{j:02d}' for i in range(n) for j in range(i+1, n) if adj[i, j]]
ans = ','.join(edges) + '|' + ','.join(map(str, perm))
print(ans)
open('work/answer05.txt', 'w').write(ans)
