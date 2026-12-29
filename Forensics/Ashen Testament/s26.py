"""Stage 26: Projection Calc (sampled linear solve) and The Twelve Notices (affine clocks mod 10007)."""
import json, random, collections, itertools, sys
sys.path.append('.')
from gf import solve
q = json.load(open('work/s26/r1/projection.json')); W, H = q['width'], q['height']; P = 10007
tot = [[1 if i // W == r else 0 for i in range(W*H)] + [q['row_totals'][r]] for r in range(H)]
tot += [[1 if i % W == c else 0 for i in range(W*H)] + [q['column_totals'][c]] for c in range(W)]
ms = q['measurements']; rng = random.Random(8)
while True:
    x = solve(tot + [m['mask'] + [m['reading']] for m in rng.sample(ms, 25)], P)
    if x is None or any(v > q['max_cell'] for v in x): continue
    bad = [m['id'] for m in ms if sum(a*b for a, b in zip(m['mask'], x)) != m['reading']]
    if len(bad) == q['faults'] and all(sum(r[i]*x[i] for i in range(W*H)) == r[-1] for r in tot): break
a1 = ''.join(map(str, x)) + '|' + ','.join(sorted(bad)); print(a1)
o = json.load(open('work/s26/r2/observations.json'))
cal = collections.defaultdict(list)
for d, g, l in o['calibration']: cal[d].append((g, l))
clk = {}
for d, pts in cal.items():
    clk[d] = max(((a, b) for a in range(2, 8) for g, l in pts for b in [(l - a*g) % P]), key=lambda ab: sum((ab[0]*g+ab[1]) % P == l for g, l in pts))
    a, b = clk[d]; print(d, a, b, sum((a*g+b) % P == l for g, l in pts), len(pts))
ev = collections.defaultdict(collections.Counter)
for d, e, l in o['logs']:
    a, b = clk[d]; t = (l - b)*pow(a, -1, P) % P
    ev[e][t] += 1
true = {}
for e, c in ev.items():
    t, k = c.most_common(1)[0]
    print(e, c.most_common(3))
    if k >= 2 and 1000 <= t <= 4000: true[e] = t
a2 = ','.join(sorted(true, key=true.get)); print(len(true), a2)
open('work/s26/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
