# Line of Sight: candidate points = exact pairwise ray intersections (forward); pick the point hit by 18 rays
import json, sys, itertools
from fractions import Fraction as F
j = json.load(open(sys.argv[1]))['observations'][0]['json']
rays = [(r[0], tuple(r[1]), tuple(r[2])) for r in j['rays']]
spec = json.load(open(sys.argv[1]))['specification']
import re
want = int(re.search(r'(\w+) rays have a common genuine', spec).group(1)) if False else None
words = {'Eighteen': 18, 'Seventeen': 17, 'Sixteen': 16, 'Nineteen': 19, 'Twenty': 20, 'Fifteen': 15, 'Fourteen': 14, 'Twelve': 12, 'Thirteen': 13, 'Eleven': 11, 'Ten': 10}
m = re.match(r'.*?(\w+) rays have a common genuine', spec, re.S); want = words[m.group(1)]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def dot(a, b): return sum(x*y for x, y in zip(a, b))
def sub(a, b): return tuple(x-y for x, y in zip(a, b))
def inter(r1, r2):
    _, s1, d1 = r1; _, s2, d2 = r2
    c = cross(d1, d2); cc = dot(c, c)
    if cc == 0: return None
    w = sub(s2, s1)
    if dot(w, c) != 0: return None            # skew
    t = F(dot(cross(w, d2), c), cc)           # s1 + t d1 = s2 + u d2
    if t < 0: return None
    return tuple(s + t * d for s, d in zip(s1, d1))
def hits(pt, r):
    _, s, d = r; w = sub(pt, s)
    if cross(w, d) != (0, 0, 0): return False
    t = F(dot(w, d), dot(d, d))
    return t >= 0
cands = {}
for a, b in itertools.combinations(rays, 2):
    p = inter(a, b)
    if p is not None: cands[p] = cands.get(p, 0) + 1
best = []
for p in cands:
    n = sum(hits(p, r) for r in rays)
    best.append((n, p))
best.sort(reverse=True)
print(best[:5], 'want', want)
top = [p for n, p in best if n == want]
assert len(top) == 1, top
pt = top[0]
assert all(x.denominator == 1 for x in pt)
others = sorted(r[0] for r in rays if not hits(pt, r))
ans = ','.join(str(int(x)) for x in pt) + '|' + ','.join(others)
print(ans); open(sys.argv[2], 'w').write(ans)
