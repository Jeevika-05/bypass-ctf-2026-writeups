# Anonymous Landmarks: plate = s * signed_perm(base) + t ; vote translation for each (perm, sign, s)
import json, sys, itertools, hashlib, collections
j = json.load(open(sys.argv[1]))['observations'][0]['json']
base = j['base']; plate = [tuple(p) for p in j['plate']]
best = None
for perm in ((0, 1), (1, 0)):
    for sx, sy in itertools.product((1, -1), repeat=2):
        for s in range(2, 6):
            tr = collections.Counter()
            for lab, x, y in base:
                v = (x, y); px, py = sx * v[perm[0]], sy * v[perm[1]]
                for qx, qy in plate: tr[(qx - s * px, qy - s * py)] += 1
            (t, n), = tr.most_common(1)
            if best is None or n > best[0]: best = (n, perm, sx, sy, s, t)
n, perm, sx, sy, s, t = best
print('best votes', n, best)
ps = set(plate); out = []
for lab, x, y in base:
    v = (x, y); q = (s * sx * v[perm[0]] + t[0], s * sy * v[perm[1]] + t[1])
    if q in ps: out.append(lab)
ans = ','.join(sorted(out)); print(len(out), ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
