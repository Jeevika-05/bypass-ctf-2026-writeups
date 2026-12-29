# Anisotropic Survey: plate = (sx*v[p0]+tx, sy*v[p1]+ty), optional axis exchange, scales 2..6 (also tries negative scales); vote translation
import json, sys, itertools, hashlib, collections
j = json.load(open(sys.argv[1]))['observations'][0]['json']
print({k: (v if k not in ('base', 'plate') else len(v)) for k, v in j.items()})
base = j['base']; plate = [tuple(p) for p in j.get('plate', j.get('unlabelled'))]
best = None
for perm in ((0, 1), (1, 0)):
    for sx in [s for s in range(2, 7)] + [-s for s in range(2, 7)]:
        for sy in [s for s in range(2, 7)] + [-s for s in range(2, 7)]:
            tr = collections.Counter()
            for lab, x, y in base:
                v = (x, y); px, py = sx * v[perm[0]], sy * v[perm[1]]
                for qx, qy in plate: tr[(qx - px, qy - py)] += 1
            (t, n), = tr.most_common(1)
            if best is None or n > best[0]: best = (n, perm, sx, sy, t)
n, perm, sx, sy, t = best
print('best votes', best)
ps = set(plate); out = []
for lab, x, y in base:
    v = (x, y); q = (sx * v[perm[0]] + t[0], sy * v[perm[1]] + t[1])
    if q in ps: out.append(lab)
ans = ','.join(sorted(out)); print(len(out), ans, hashlib.sha256(ans.encode()).hexdigest() == j.get('answer_sha256'))
open(sys.argv[2], 'w').write(ans)
