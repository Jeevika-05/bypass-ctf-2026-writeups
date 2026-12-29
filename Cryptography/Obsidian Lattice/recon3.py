import json, itertools, collections
d = json.load(open('work/Obsidian_Lattice.json'))
B = d['bench']
def isp(n): return n > 1 and all(n % q for q in range(2, int(n**.5)+1))
def nullvec(rows, p):
    """one-dimensional null space of rows mod p, else None"""
    m = [list(r) for r in rows]; n = len(m[0]); piv = []; rk = 0
    for c in range(n):
        s = next((i for i in range(rk, len(m)) if m[i][c] % p), None)
        if s is None: continue
        m[rk], m[s] = m[s], m[rk]; inv = pow(m[rk][c], -1, p)
        m[rk] = [v*inv % p for v in m[rk]]
        for i in range(len(m)):
            if i != rk and m[i][c]:
                m[i] = [(x - m[i][c]*y) % p for x, y in zip(m[i], m[rk])]
        piv.append(c); rk += 1
    free = [c for c in range(n) if c not in piv]
    if len(free) != 1: return None
    v = [0]*n; v[free[0]] = 1
    for i, c in enumerate(piv): v[c] = -m[i][free[0]] % p
    return v
feat = [[a*b, a, b, c, r, 1] for a, b, c, r in B]
best = []
for p in range(max(max(r) for r in B)+1, 70000):
    if not isp(p): continue
    for trip in itertools.combinations(range(8), 3):
        v = nullvec([[feat[i][0], feat[i][3], feat[i][4], feat[i][5]] for i in trip], p)
        if not v: continue
        fit = sum((v[0]*f[0] + v[1]*f[3] + v[2]*f[4] + v[3]) % p == 0 for f in feat)
        if fit > 4: best.append((fit, p, v))
best.sort(reverse=True)
print(best[:5])
