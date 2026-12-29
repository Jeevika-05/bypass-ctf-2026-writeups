import json, sys, itertools, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
Wd = j['width']; pr = j['probes']; tg = j['target']
bit = lambda v, i: (v >> i) & 1
model = []  # per bit i: (c, a[list], pair)
def solve_gf2(rows, rhs, nv):
    # rows: list of int masks; returns solution mask or None
    piv = {}
    for m, r in zip(rows, rhs):
        for col, (pm, pr_) in piv.items():
            if (m >> col) & 1: m ^= pm; r ^= pr_
        if m == 0:
            if r: return None
            continue
        col = m.bit_length() - 1
        for c2 in list(piv):
            pm, pr_ = piv[c2]
            if (pm >> col) & 1: piv[c2] = (pm ^ m, pr_ ^ r)
        piv[col] = (m, r)
    sol = 0
    for col, (pm, r) in piv.items():
        if r: sol |= 1 << col
    return sol if len(piv) == nv else (sol, 'underdetermined')
for i in range(Wd):
    pairs = [None] if i < 2 else list(itertools.combinations(range(i), 2))
    found = []
    for pair in pairs:
        rows = []; rhs = []
        for x, y in pr:
            m = 1  # constant
            for jj in range(i): m |= bit(x, jj) << (1 + jj)
            t = bit(y, i) ^ bit(x, i)
            if pair is not None: t ^= bit(x, pair[0]) & bit(x, pair[1])
            rows.append(m); rhs.append(t)
        s = solve_gf2(rows, rhs, i + 1)
        if s is not None: found.append((pair, s))
    if len(found) != 1: print('bit', i, 'candidates', len(found), [f[0] for f in found][:5])
    pair, s = found[0]
    if isinstance(s, tuple): print('bit', i, 'underdetermined'); s = s[0]
    model.append((s & 1, [(s >> (1 + jj)) & 1 for jj in range(i)], pair))
def inverse(y):
    x = 0
    for i in range(Wd):
        c, a, pair = model[i]
        t = bit(y, i) ^ c
        for jj in range(i):
            if a[jj]: t ^= bit(x, jj)
        if pair is not None: t ^= bit(x, pair[0]) & bit(x, pair[1])
        x |= t << i
    return x
def forward(x):
    y = 0
    for i in range(Wd):
        c, a, pair = model[i]; t = bit(x, i) ^ c
        for jj in range(i):
            if a[jj]: t ^= bit(x, jj)
        if pair is not None: t ^= bit(x, pair[0]) & bit(x, pair[1])
        y |= t << i
    return y
assert all(forward(x) == y for x, y in pr), 'model mismatch'
xs = [inverse(y) for y in tg]
data = b''.join(v.to_bytes(3, 'little') for v in xs); print(data)
h = hashlib.sha256(data.rstrip(b'\0')).hexdigest() == j['answer_sha256']
h2 = hashlib.sha256(data[:32]).hexdigest() == j['answer_sha256']; print(h, h2)
msg = data.rstrip(b'\0').decode(); print(msg)
open(sys.argv[2], 'w').write(msg)
