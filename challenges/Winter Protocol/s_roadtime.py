import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds


def robust(A, t, lb, ub):
    m, n = A.shape
    M = np.abs(t) + np.abs(A) @ np.maximum(np.abs(lb), np.abs(ub)) + 1
    cons = [LinearConstraint(np.hstack([A, -np.diag(M)]), -np.inf, t),
            LinearConstraint(np.hstack([A, np.diag(M)]), t, np.inf)]
    r = milp(np.r_[np.zeros(n), np.ones(m)], constraints=cons,
             integrality=np.ones(n + m),
             bounds=Bounds(np.r_[lb, np.zeros(m)], np.r_[ub, np.ones(m)]),
             options={'time_limit': 90})
    return np.round(r.x[:n]).astype(int), np.round(r.x[n:]).sum()


def solve(data):
    d = data if 'edges' in data else data['observations.json']
    edges = [tuple(sorted(e)) for e in d['edges']]
    ix = {e: i for i, e in enumerate(edges)}
    A = []
    t = []
    for path, total in d['itineraries']:
        row = np.zeros(len(edges))
        for u, v in zip(path, path[1:]):
            row[ix[tuple(sorted((u, v)))]] += 1
        A.append(row)
        t.append(total)
    A = np.array(A)
    t = np.array(t)
    n = A.shape[1]
    x, bad = robust(A, t, np.full(n, 2), np.full(n, 41))
    return ",".join(map(str, x))
