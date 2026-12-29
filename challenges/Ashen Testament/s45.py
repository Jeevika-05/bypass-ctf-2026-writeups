"""Stage 45: Drift Register (clock fitting) and Relative Datum (frame network + 3-D multilateration)."""
import json, collections, itertools, random
q = json.load(open('work/s45/r1/clock-register.json'))
cal = collections.defaultdict(list)
for c in q['calibration']: cal[c['device']].append((c['reference'], c['raw']))
par = {}
(lo, hi), (plo, phi) = q['bias_bounds'], q['step_period_bounds']
for d, pts in cal.items():
    fits = []
    for g in q['gain_options']:
        for p in range(plo, phi+1):
            b, c = collections.Counter(r - g*t - t//p for t, r in pts).most_common(1)[0]
            if c == len(pts) - q['bad_per_device'] and lo <= b <= hi: fits.append((g, b, p))
    assert len(fits) == 1, (d, fits); par[d] = fits[0]
ev = []
for e in q['events']:
    g, b, p = par[e['device']]; t = (e['raw'] - b)*p//(g*p + 1)
    sols = [x for x in range(t-20, t+21) if g*x + b + x//p == e['raw']]
    assert len(sols) == 1, (e, sols); ev.append((sols[0], e['id']))
assert len({t for t, _ in ev}) == len(ev)
a1 = ','.join(i for _, i in sorted(ev)) + '|' + ';'.join(f'{d}:{par[d][0]},{par[d][1]},{par[d][2]}' for d in sorted(par)); print(a1[-200:])
rc = json.load(open('work/s45/r2/relative-control.json')); br = json.load(open('work/s45/r2/beacon-ranges.json'))
def apply(t, x):
    axes, signs, k, off = t
    return tuple(k*signs[i]*x[axes[i]] + off[i] for i in range(3))
T = {rc['global_frame']: ((0, 1, 2), (1, 1, 1), 1, (0, 0, 0))}
while len(T) < len(rc['frames']):
    progress = False
    for f in rc['frames']:
        if f in T: continue
        data = []
        for t in rc['ties']:
            if t['a'] == f and t['b'] in T: data.append((t['a_local'], apply(T[t['b']], t['b_local'])))
            if t['b'] == f and t['a'] in T: data.append((t['b_local'], apply(T[t['a']], t['a_local'])))
        if not data: continue
        best = []
        for axes in itertools.permutations(range(3)):
            for signs in itertools.product((1, -1), repeat=3):
                for k in rc['scales']:
                    off, c = collections.Counter(tuple(g[i] - k*signs[i]*x[axes[i]] for i in range(3)) for x, g in data).most_common(1)[0]
                    best.append((c, axes, signs, k, off))
        best.sort(reverse=True)
        if best[0][0] >= rc['genuine_per_pair'] and best[0][0] > best[1][0]:
            T[f] = best[0][1:]; progress = True; print(f, T[f], best[0][0], len(data))
    assert progress
badc = sorted(t['id'] for t in rc['ties'] if apply(T[t['a']], t['a_local']) != apply(T[t['b']], t['b_local']))
st = [(s['id'], apply(T[s['frame']], s['local']), s['squared_range']) for s in br['stations']]
def det3(m): return (m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1]) - m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0]) + m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]))
rng = random.Random(13); lo, hi = br['bounds']
for it in range(200000):
    a, *rest = rng.sample(st, 4)
    A = [[2*(b[1][i] - a[1][i]) for i in range(3)] for b in rest]
    c = [a[2] - b[2] + sum(v*v for v in b[1]) - sum(v*v for v in a[1]) for b in rest]
    D = det3(A)
    if not D: continue
    x = []
    for i in range(3):
        v, r = divmod(det3([[c[j] if col == i else A[j][col] for col in range(3)] for j in range(3)]), D)
        if r: break
        x.append(v)
    if len(x) < 3 or not all(lo <= v <= hi for v in x): continue
    fit = [i for i, p, r in st if sum((x[k]-p[k])**2 for k in range(3)) == r]
    if len(fit) == br['genuine_ranges']: break
bads = sorted(i for i, _, _ in st if i not in fit)
a2 = f"{x[0]},{x[1]},{x[2]}|{','.join(badc)}|{','.join(bads)}"; print(a2)
open('work/s45/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
