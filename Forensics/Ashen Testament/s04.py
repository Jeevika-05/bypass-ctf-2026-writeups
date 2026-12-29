"""Stage 4: Meridian Ash (datum fit + trilateration) and Overlapping Export."""
import json, collections, itertools, hashlib
c = json.load(open('work/s04/r1/control-points.json')); s = json.load(open('work/s04/r1/surveys.json'))
def apply(t, p):
    swap, sx, sy, k, tx, ty = t
    x, y = (p[1], p[0]) if swap else p
    return (k*sx*x + tx, k*sy*y + ty)
frames = {}
for f in sorted({t['frame'] for t in c['ties']}):
    ties = [t for t in c['ties'] if t['frame'] == f]
    cnt = collections.Counter()
    for swap, sx, sy, k in itertools.product((0, 1), (1, -1), (1, -1), c['scales']):
        for t in ties:
            q = apply((swap, sx, sy, k, 0, 0), t['local'])
            cnt[(swap, sx, sy, k, t['global'][0]-q[0], t['global'][1]-q[1])] += 1
    print(f, len(ties), cnt.most_common(3))
    frames[f] = cnt.most_common(1)[0][0]
badc = sorted(t['id'] for t in c['ties'] if apply(frames[t['frame']], t['local']) != tuple(t['global']))
st = [(x['id'], apply(frames[x['frame']], x['local']), x['square_range']) for x in s['stations']]
def fits(g): return [i for i, p, r in st if (g[0]-p[0])**2 + (g[1]-p[1])**2 == r]
found = {}
for (_, a, ra), (_, b, rb), (_, d, rd) in itertools.combinations(st, 3):
    a1, b1, c1 = 2*(b[0]-a[0]), 2*(b[1]-a[1]), ra-rb + b[0]**2+b[1]**2 - a[0]**2-a[1]**2
    a2, b2, c2 = 2*(d[0]-a[0]), 2*(d[1]-a[1]), ra-rd + d[0]**2+d[1]**2 - a[0]**2-a[1]**2
    det = a1*b2 - a2*b1
    if not det: continue
    x, rx = divmod(c1*b2 - c2*b1, det); y, ry = divmod(a1*c2 - a2*c1, det)
    if rx or ry or abs(x) > 2048 or abs(y) > 2048 or (x, y) in found: continue
    f = fits((x, y))
    if len(f) >= 3: found[x, y] = f
top = sorted(found, key=lambda g: -len(found[g]))[:3]
print('stations', len(st), [(g, len(found[g])) for g in top])
g = next(g for g in top if len(found[g]) == 19)
badr = sorted(i for i, _, _ in st if i not in found[g])
a1 = f"{g[0]},{g[1]}|{','.join(badc)}|{','.join(badr)}"
print(a1)
o = json.load(open('work/s04/r2/observations.json'))
src = {}
for start, rot, cells in o['records']:
    n = len(cells)
    for i, v in enumerate(cells):
        k = (start + (i + rot) % n) % 101
        assert src.setdefault(k, v) == v, 'rotation convention'
a2 = ','.join(str(src[i]) for i in o['indices'])
print(a2, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s04/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
