import json, sys, numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
j = json.load(open(sys.argv[1]))['observations'][0]['json']
W, H = j['width'], j['height']; M = j['measurements']; F = j['faults']; n = W * H; K = len(M)
nv = n + K  # x cells + bad_k binaries
A = []; lo = []; hi = []
for r in range(H):
    row = np.zeros(nv); row[r * W:(r + 1) * W] = 1; A.append(row); lo.append(j['row_totals'][r]); hi.append(j['row_totals'][r])
for c in range(W):
    row = np.zeros(nv); row[[r * W + c for r in range(H)]] = 1; A.append(row); lo.append(j['column_totals'][c]); hi.append(j['column_totals'][c])
BIG = 3 * 36 + 100
for k, m in enumerate(M):
    mask = np.array(m['mask'], float); rd = m['reading']
    row = np.zeros(nv); row[:n] = mask; row[n + k] = -BIG; A.append(row); lo.append(-np.inf); hi.append(rd)       # dot - BIG*bad <= rd
    row = np.zeros(nv); row[:n] = mask; row[n + k] = BIG; A.append(row); lo.append(rd); hi.append(np.inf)        # dot + BIG*bad >= rd
row = np.zeros(nv); row[n:] = 1; A.append(row); lo.append(F); hi.append(F)
bounds = Bounds(np.zeros(nv), np.concatenate([np.full(n, j['max_cell']), np.ones(K)]))
integrality = np.ones(nv)
res = milp(np.zeros(nv), constraints=LinearConstraint(np.array(A), lo, hi), integrality=integrality, bounds=bounds)
print(res.status, res.message)
x = np.round(res.x[:n]).astype(int); bad = [k for k in range(K) if res.x[n + k] > 0.5]
real = [k for k, m in enumerate(M) if int(np.dot(m['mask'], x)) != m['reading']]
print('bad', len(bad), 'actual mismatches', len(real), real == bad)
ans = ''.join(map(str, x)) + '|' + ','.join(sorted(M[k]['id'] for k in real)); print(ans)
open(sys.argv[2], 'w').write(ans)
