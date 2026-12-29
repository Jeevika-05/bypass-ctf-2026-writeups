import json, sys, random, hashlib, itertools
j = json.load(open(sys.argv[1]))['observations'][0]['json']; P = j['p']; sh = j['shares']; print(sh[:3])
xs = {}
for x in range(1, 101): xs.setdefault(((x * x + 17 * x + 9) % P, (x ** 3 + 3 * x) % P), x)
pts = []
for a, b, v in sh:
    x = xs.get((a, b))
    if x is None: print('unmatched position', a, b)
    else: pts.append((x, v))
print(len(pts), 'points')
def interp(pp):
    n = len(pp); coef = [0] * n
    for i, (xi, yi) in enumerate(pp):
        num = [1]; den = 1
        for jx, (xj, _) in enumerate(pp):
            if jx == i: continue
            num = [((num[k - 1] if k else 0) - xj * (num[k] if k < len(num) else 0)) % P for k in range(len(num) + 1)]
            den = den * (xi - xj) % P
        f = yi * pow(den, -1, P) % P
        for k in range(n): coef[k] = (coef[k] + f * num[k]) % P
    return coef
ev = lambda c, x: sum(ci * pow(x, k, P) for k, ci in enumerate(c)) % P
best = (0, None); random.seed(3)
for it in range(20000):
    sub = random.sample(pts, 12); c = interp(sub)
    n = sum(1 for x, y in pts if ev(c, x) == y)
    if n > best[0]: best = (n, c)
    if n >= len(pts) - 9: break
print(best[0], 'inliers of', len(pts))
ans = ','.join(map(str, best[1])); print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
