import json, itertools, hashlib, collections
from fractions import Fraction as F
j = json.load(open('work/pages/p11.json'))['evidence'][0]['json']
by = collections.defaultdict(list)
for ch, t, v in j['tie_points']: by[ch].append((t, v))
model = {}
for ch, pts in by.items():
    best = (None, -1)
    for (t1, v1), (t2, v2), (t3, v3) in itertools.combinations(pts, 3):
        if len({t1, t2, t3}) < 3: continue
        d12 = F(v2 - v1, t2 - t1); d23 = F(v3 - v2, t3 - t2)
        a = (d23 - d12) / (t3 - t1)
        if a.denominator != 1 or a <= 0: continue
        b = d12 - a * (t1 + t2); c = v1 - a * t1 * t1 - b * t1
        if b.denominator != 1 or c.denominator != 1: continue
        a, b, c = int(a), int(b), int(c)
        n = sum(1 for t, v in pts if a * t * t + b * t + c == v)
        if n > best[1]: best = ((a, b, c), n)
    model[ch] = best; print(ch, len(pts), best)
out = []
for ch, v in j['targets']:
    a, b, c = model[ch][0]
    # solve a t^2 + b t + c - v = 0 for integer t in [0,100000)
    D = b * b - 4 * a * (c - v)
    import math
    r = math.isqrt(D); assert r * r == D, (ch, v)
    ts = [t for t in ((-b + r) // (2 * a), (-b - r) // (2 * a)) if 0 <= t < 100000 and a * t * t + b * t + c == v]
    assert len(ts) == 1, (ch, v, ts); out.append(ts[0])
ans = ','.join(map(str, out)); print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open('work/pages/a11.txt', 'w').write(ans)
