# Threefold Budget: 3-D knapsack by meet in the middle (numpy); ties -> lexicographically smallest sorted ID list
import json, sys
import numpy as np
j = json.load(open(sys.argv[1]))['observations'][0]['json']
items = sorted(j['items'], key=lambda i: i['id']); B = np.array(j['budgets']); n = len(items); h = n // 2
def enum(sub):
    m = len(sub); N = 1 << m
    C = np.zeros((N, 3), dtype=np.int64); V = np.zeros(N, dtype=np.int64)
    for k, it in enumerate(sub):
        bit = ((np.arange(N) >> k) & 1).astype(bool)
        C[bit] += np.array(it['costs']); V[bit] += it['value']
    return C, V
CL, VL = enum(items[:h]); CR, VR = enum(items[h:])
okL = np.all(CL <= B, axis=1); okR = np.all(CR <= B, axis=1)
li = np.nonzero(okL)[0]; ri = np.nonzero(okR)[0]
best = -1; bests = []
for a in li:
    rem = B - CL[a]
    m = np.all(CR[ri] <= rem, axis=1)
    if not m.any(): continue
    vals = VR[ri][m]; top = vals.max(); tot = VL[a] + top
    idxs = ri[m][vals == top]
    if tot > best: best = tot; bests = []
    if tot == best: bests += [(a, int(b)) for b in idxs]
def ids(a, b):
    return [items[k]['id'] for k in range(h) if a >> k & 1] + [items[h + k]['id'] for k in range(n - h) if b >> k & 1]
cands = sorted(ids(a, b) for a, b in bests)
print('best', best, 'ties', len(cands))
ans = '%d|%s' % (best, ','.join(cands[0])); print(ans)
open(sys.argv[2], 'w').write(ans)
