#!/usr/bin/env python3
"""Note 17: permutation + gain/bias from calibration, exact models from A (RANSAC), B picks the genuine one."""
import json, random, numpy as np
d = json.load(open('work/page17.txt', encoding='utf-8'))
ev = {e['name']: e['json'] for e in d['evidence']}
cal, A, B = ev['calibration.json'], ev['instrument-a.json'], ev['instrument-b.json']
pairs = cal['feature_pairs']
perm = []
for i in range(8):
    s = sorted(((sum(p['sensor_b'][i] == p['canonical'][j] for p in pairs), j) for j in range(8)), reverse=True)
    assert s[0][0] >= len(pairs) - cal['feature_pair_faults'] > s[1][0], s[:2]
    perm.append(s[0][1])
assert sorted(perm) == list(range(8))
Q = cal['quantum']
quant = lambda g, b, m: (g*m + b) // Q * Q
gb = []
for g in cal['gain_options']:
    for b in range(cal['bias_bounds'][0], cal['bias_bounds'][1] + 1):
        bad = sum(quant(g, b, r['level']) != r['reading'] for r in cal['gain_calibration'])
        if bad <= cal['gain_faults']: gb.append((bad, g, b))
print('perm', perm, 'gain/bias candidates', gb)

XA = np.array([[1] + r['features'] for r in A['rows']])
yA = np.array([r['reading'] for r in A['rows']])
XB = []
for r in B['rows']:
    x = [0] * 8
    for i, j in enumerate(perm): x[j] = r['features'][i]
    XB.append([1] + x)
XB, yB = np.array(XB), np.array([r['reading'] for r in B['rows']])
random.seed(0)
models = set()
for it in range(60000):
    idx = random.sample(range(len(XA)), 9)
    try: c = np.linalg.solve(XA[idx], yA[idx])
    except np.linalg.LinAlgError: continue
    ci = np.rint(c).astype(int)
    if np.abs(c - ci).max() > 1e-6 or np.abs(ci).max() > 27: continue
    if (XA @ ci == yA).sum() >= 15: models.add(tuple(ci.tolist()))
sols = []
for c in models:
    badA = [r['id'] for r, ok in zip(A['rows'], XA @ np.array(c) == yA) if not ok]
    for _, g, b in gb:
        ok = quant(g, b, XB @ np.array(c)) == yB
        badB = [r['id'] for r, o in zip(B['rows'], ok) if not o]
        print('model', c, 'g,b', g, b, 'rejects A', len(badA), 'B', len(badB))
        if len(badA) == A['bad_count'] and len(badB) == B['bad_count']:
            sols.append(','.join(map(str, c)) + '|' + ','.join(map(str, perm)) + f'|{g},{b}|' + ','.join(sorted(badA + badB)))
assert len(set(sols)) == 1, len(sols)
print(sols[0])
open('work/answer17.txt', 'w').write(sols[0])
