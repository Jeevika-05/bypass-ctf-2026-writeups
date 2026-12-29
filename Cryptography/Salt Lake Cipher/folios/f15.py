import random, sys
from common import *
sys.path.insert(0, ROOT)
from solve import solve_linear

f = load(15)
rng = random.Random(0)

c = f["Frozen Recurrence"]
o = obs(c, "recurrence.json")
p, n, traces = o["modulus"], o["order"], o["traces"]
pred = lambda co, hist: sum(a * v for a, v in zip(co, hist[::-1][:n])) % p
first = [(t[:n][::-1], t[n]) for t in traces]
best = None
for _ in range(5000):
    sub = rng.sample(first, n)
    co = solve_linear([r for r, _ in sub], [v for _, v in sub], p)
    if co:
        score = sum(pred(co, r[::-1]) == v for r, v in first)
        if score > len(first) * 0.7:
            best = co
            break
for t in traces:                                     # exactly one altered record each
    s = t[:n]
    while len(s) < len(t):
        s.append(pred(best, s))
    assert sum(a != b for a, b in zip(s, t)) == 1
key = next(k for k in o if "seed" in k and k != "traces")
s = list(o[key])
for _ in range(32):
    s.append(pred(best, s))
check(c, "%s|%s" % (",".join(map(str, best)), ",".join(map(str, s[-32:]))))

c = f["Composite-Ring Cipher"]
o = obs(c, "observations.json")
m, probes = o["modulus"], o["probes"]


def solve_ring(rows, rhs):
    A = [r + [v] for r, v in zip(rows, rhs)]
    k = len(rows[0])
    for col in range(k):
        i = next((i for i in range(col, len(A)) if A[i][col] & 1), None)
        if i is None:
            return None
        A[col], A[i] = A[i], A[col]
        inv = pow(A[col][col], -1, m)
        A[col] = [v * inv % m for v in A[col]]
        for j in range(len(A)):
            if j != col:
                fct = A[j][col]
                A[j] = [(a - fct * b) % m for a, b in zip(A[j], A[col])]
    return [A[i][k] for i in range(k)]


size = len(probes[0][0])
rows = []
for c_ in range(size):
    data = [(x + [1], y[c_]) for x, y in probes]
    for _ in range(100000):
        sub = rng.sample(data, size + 1)
        v = solve_ring([r for r, _ in sub], [t for _, t in sub])
        if v and sum(sum(a * b for a, b in zip(r, v)) % m != t for r, t in data) <= 4:
            rows.append(v)
            break
M, b = [r[:size] for r in rows], [r[size] for r in rows]
words = []
for y in o["target"]:
    words += solve_ring(M, [(u - v) % m for u, v in zip(y, b)])
raw = b"".join(w.to_bytes(2, "big") for w in words)
print(raw)
check(c, raw.rstrip(b"\0").decode())
