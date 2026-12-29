# Split Codeword: monic deg-9 poly over F_p, some samples false; RANSAC (9-point interpolation of f-x^9), roots by exhaustive evaluation
import json, sys, random, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
p = j['p']; obs = [tuple(o) for o in j['observations']]; D = 9
def interp(pts):  # degree <= 8 poly through 9 points, returns coeffs low->high (mod p)
    n = len(pts); A = [[pow(x, k, p) for k in range(n)] + [(y - pow(x, D, p)) % p] for x, y in pts]
    for c in range(n):
        piv = next((i for i in range(c, n) if A[i][c]), None)
        if piv is None: return None
        A[c], A[piv] = A[piv], A[c]; inv = pow(A[c][c], -1, p); A[c] = [v * inv % p for v in A[c]]
        for i in range(n):
            if i != c and A[i][c]:
                f = A[i][c]; A[i] = [(a - f * b) % p for a, b in zip(A[i], A[c])]
    return [A[i][n] for i in range(n)]
def ev(co, x): return (pow(x, D, p) + sum(c * pow(x, k, p) for k, c in enumerate(co))) % p
rnd = random.Random(1); sols = set()
for _ in range(20000):
    pts = rnd.sample(obs, D)
    if len({x for x, _ in pts}) < D: continue
    co = interp(pts)
    if co is None: continue
    good = sum(ev(co, x) == y for x, y in obs)
    if good >= len(obs) - 5:
        roots = tuple(x for x in range(p) if ev(co, x) == 0)
        sols.add((tuple(co), roots, good))
print(len(sols), [(s[1], s[2]) for s in sols])
ok = [s for s in sols if len(s[1]) == 9]
assert len(ok) == 1, ok
ans = ','.join(map(str, ok[0][1])); print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
