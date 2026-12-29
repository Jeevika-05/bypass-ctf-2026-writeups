"""Integer program: cell values 0..3, exact totals, exactly `faults` projections may be wrong."""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def solve(ev):
    j = ev["projection.json"]
    W, H, M, F = j["width"], j["height"], j["measurements"], j["faults"]
    n, K, top = W * H, len(M), j["max_cell"]
    A, lo, hi = [], [], []

    def add(row, low, high):
        A.append(row), lo.append(low), hi.append(high)

    for r in range(H):
        row = np.zeros(n + K); row[r * W:(r + 1) * W] = 1
        add(row, j["row_totals"][r], j["row_totals"][r])
    for c in range(W):
        row = np.zeros(n + K); row[[r * W + c for r in range(H)]] = 1
        add(row, j["column_totals"][c], j["column_totals"][c])
    big = top * n + 100
    for k, m in enumerate(M):
        row = np.zeros(n + K); row[:n] = m["mask"]; row[n + k] = -big
        add(row, -np.inf, m["reading"])
        row = np.zeros(n + K); row[:n] = m["mask"]; row[n + k] = big
        add(row, m["reading"], np.inf)
    row = np.zeros(n + K); row[n:] = 1
    add(row, 0, F)
    res = milp(np.zeros(n + K), constraints=LinearConstraint(np.array(A), lo, hi), integrality=np.ones(n + K),
               bounds=Bounds(np.zeros(n + K), np.concatenate([np.full(n, top), np.ones(K)])))
    assert res.status == 0, res.message
    x = np.round(res.x[:n]).astype(int)
    bad = sorted(m["id"] for m in M if int(np.dot(m["mask"], x)) != m["reading"])
    assert len(bad) == F, bad
    return "".join(map(str, x)) + "|" + ",".join(bad)
