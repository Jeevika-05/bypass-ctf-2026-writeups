"""Stage 27: Triangular Function (solve bitwise over GF(2)) and Network Projection (adjacency recovery)."""
import json, itertools, hashlib, random, sys
sys.path.append('.')
from gf import solve
o = json.load(open('work/s27/r1/observations.json')); W = o['width']; pr = o['probes']
N = len(pr); col = lambda vals, b: sum((v >> b & 1) << n for n, v in enumerate(vals))
X = [col([p[0] for p in pr], b) for b in range(W)]; Y = [col([p[1] for p in pr], b) for b in range(W)]
ONE = (1 << N) - 1
def fit(cols, rhs):
    """GF(2): find subset of columns XORing to rhs, else None."""
    piv = {}
    for i, c in enumerate(cols):
        tag = 1 << i
        for b, (pv, pt) in piv.items():
            if c >> b & 1: c ^= pv; tag ^= pt
        if c: piv[c.bit_length() - 1] = (c, tag)
    tag = 0
    for b, (pv, pt) in sorted(piv.items(), reverse=True):
        if rhs >> b & 1: rhs ^= pv; tag ^= pt
    return None if rhs else tag
model = []
for i in range(W):
    pairs = list(itertools.combinations(range(i), 2)) if i >= 2 else [None]
    hits = []
    for pair in pairs:
        r = Y[i] ^ X[i] ^ (X[pair[0]] & X[pair[1]] if pair else 0)
        s = fit([ONE] + X[:i], r)
        if s is not None: hits.append((pair, s))
    assert len(hits) == 1, (i, len(hits))
    model.append(hits[0])
def inv(y):
    x = 0
    for i, (pair, s) in enumerate(model):
        b = (y >> i & 1) ^ (s & 1) ^ (bin((s >> 1) & x).count('1') & 1)
        if pair: b ^= (x >> pair[0] & 1) & (x >> pair[1] & 1)
        x |= b << i
    return x
data = b''.join(inv(y).to_bytes(3, 'little') for y in o['target'])
a1 = data.rstrip(b'\0').decode(); print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s27/r2/network.json')); n = len(q['nodes']); P = 1000003
lab = q['label_calibration']
perm = [max(range(n), key=lambda i: sum(e[j] == c[i] for c, e in lab)) for j in range(n)]
assert sorted(perm) == list(range(n))
tests = [(t['probe'], t['measured']) for t in q['probe_tests']]; rng = random.Random(9); adj = [None]*n
for j in range(n):
    while True:
        s = solve([list(x) + [y[j]] for x, y in rng.sample(tests, n)], P)
        if s is None or any(v > 1 for v in s): continue
        if sum(sum(a*b for a, b in zip(x, s)) != y[j] for x, y in tests) <= q['max_corrupt_per_channel']: break
    adj[perm[j]] = s
assert all(adj[a][b] == adj[b][a] for a in range(n) for b in range(n)) and not any(adj[a][a] for a in range(n))
V = q['nodes']
a2 = ','.join(sorted(f'{V[a]}>{V[b]}' for a in range(n) for b in range(a+1, n) if adj[a][b])) + '|' + ','.join(map(str, perm))
print(a2)
open('work/s27/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
