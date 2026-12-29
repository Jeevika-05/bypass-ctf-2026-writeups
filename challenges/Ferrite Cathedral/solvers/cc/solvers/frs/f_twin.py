import json, sys, random, itertools
j = json.load(open(sys.argv[1]))['observations'][0]['json']; P = j['modulus']; rows = j['rows']
print(rows[:3], sum(1 for r in rows if not r['unordered_pair']))
rows = [r for r in rows if r['unordered_pair']]; print(len(rows), 'surviving rows')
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
S = [(r['x'], sum(r['unordered_pair']) % P) for r in rows]
random.seed(7); best = (0, None)
for it in range(30000):
    sub = random.sample(S, 8); c = interp(sub); n = sum(1 for x, y in S if ev(c, x) == y)
    if n > best[0]: best = (n, c)
    if n >= len(S) - 9: break
print('sum-poly inliers', best[0], 'of', len(S)); sc = best[1]
good = [r for r in rows if ev(sc, r['x']) == sum(r['unordered_pair']) % P]; badx = sorted(r['x'] for r in rows if r not in good)
print(len(good), 'good', len(badx), 'bad', badx)
# product check
Q = [(r['x'], r['unordered_pair'][0] * r['unordered_pair'][1] % P) for r in good]
qc = interp(Q[:15]); print('product deg14 consistent', all(ev(qc, x) == y for x, y in Q))
g0 = good[0]; found = []
for bits in itertools.product((0, 1), repeat=7):
    pts = [(g0['x'], g0['unordered_pair'][0])]
    for r, b in zip(good[1:8], bits): pts.append((r['x'], r['unordered_pair'][b]))
    f = interp(pts)
    other = []
    ok = True
    for r in good:
        a, b = r['unordered_pair']; v = ev(f, r['x'])
        if v == a: other.append((r['x'], b))
        elif v == b: other.append((r['x'], a))
        else: ok = False; break
    if ok:
        g = interp(other[:8])
        if all(ev(g, x) == y for x, y in other): found.append((f, g))
print(len(found), 'solutions')
f, g = found[0]
assert f[7] != g[7] and f[7] and g[7]
a, b = sorted([f, g]); ans = ','.join(map(str, a)) + '|' + ','.join(map(str, b)) + '|' + ','.join(map(str, badx)); print(ans)
open(sys.argv[2], 'w').write(ans)
