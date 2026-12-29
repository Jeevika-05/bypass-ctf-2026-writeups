"""Stage 18: Ghost Instrument (two-model RANSAC cross-checked on B) and Drifted Public Clocks."""
import json, collections, itertools, random, hashlib, math
from fractions import Fraction
d = 'work/s18/r1/'
cal = json.load(open(d + 'calibration.json')); A = json.load(open(d + 'instrument-a.json')); B = json.load(open(d + 'instrument-b.json'))
pairs = cal['feature_pairs']; perm = []
for j in range(8):
    i = max(range(8), key=lambda i: sum(p['sensor_b'][j] == p['canonical'][i] for p in pairs)); perm.append(i)
assert sorted(perm) == list(range(8))
Q = cal['quantum']; gc = cal['gain_calibration']
fits = [(g, b) for g in cal['gain_options'] for b in range(cal['bias_bounds'][0], cal['bias_bounds'][1]+1)
        if sum((g*r['level']+b)//Q*Q == r['reading'] for r in gc) == len(gc) - cal['gain_faults']]
print('perm', perm, 'gain/bias', fits); assert len(fits) == 1
g, b = fits[0]
def solve(M):
    M = [[Fraction(v) for v in r] for r in M]; n = len(M)
    for c in range(n):
        piv = next((i for i in range(c, n) if M[i][c]), None)
        if piv is None: return None
        M[c], M[piv] = M[piv], M[c]; M[c] = [v / M[c][c] for v in M[c]]
        for i in range(n):
            if i != c and M[i][c]:
                f = M[i][c]; M[i] = [a - f*bb for a, bb in zip(M[i], M[c])]
    return [r[n] for r in M]
model = lambda co, x: co[0] + sum(c*v for c, v in zip(co[1:], x))
rows = A['rows']; need = len(rows) - A['bad_count']; rng = random.Random(4); tried = set()
for it in range(200000):
    s = solve([[1] + r['features'] + [r['reading']] for r in rng.sample(rows, 9)])
    if not s or any(v.denominator != 1 or abs(v) > 27 for v in s): continue
    co = tuple(int(v) for v in s)
    if co in tried: continue
    tried.add(co)
    badA = [r['id'] for r in rows if model(co, r['features']) != r['reading']]
    badB = [r['id'] for r in B['rows'] if (g*model(co, [None]*0 + [0]*8) if False else 0) or (g*model(co, [r['features'][perm.index(i)] for i in range(8)]) + b)//Q*Q != r['reading']]
    print('model', co, 'A good', len(rows)-len(badA), 'B good', len(B['rows'])-len(badB))
    if len(badA) == A['bad_count'] and len(badB) == B['bad_count']: break
a1 = f"{','.join(map(str, co))}|{','.join(map(str, perm))}|{g},{b}|{','.join(sorted(badA + badB))}"
print(a1)
o = json.load(open('work/s18/r2/observations.json'))
ties = collections.defaultdict(list)
for ch, t, v in o['tie_points']: ties[ch].append((t, v))
model2 = {}
for ch, pts in ties.items():
    best = None
    for tri in itertools.combinations(pts, 3):
        if len({t for t, _ in tri}) < 3: continue
        s = solve([[t*t, t, 1, v] for t, v in tri])
        if not s or any(v.denominator != 1 for v in s) or s[0] <= 0: continue
        cnt = sum(s[0]*t*t + s[1]*t + s[2] == v for t, v in pts)
        if best is None or cnt > best[0]: best = (cnt, [int(v) for v in s])
    model2[ch] = best[1]
    print(ch, best, len(pts))
ans = []
for ch, v in o['targets']:
    a, bb, c = model2[ch]
    r = math.isqrt(bb*bb - 4*a*(c - v))
    sol = [t for t in {(-bb + r)//(2*a), (-bb - r)//(2*a)} if 0 <= t < 100000 and a*t*t + bb*t + c == v]
    assert len(sol) == 1, (ch, v, sol)
    ans.append(sol[0])
a2 = ','.join(map(str, ans))
print(a2, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s18/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
