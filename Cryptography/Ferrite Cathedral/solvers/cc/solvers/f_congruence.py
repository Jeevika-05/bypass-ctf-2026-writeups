# Congruence Matrix: per prime table find x in F_p^5 satisfying all but 3 rows (5-subset solves), then CRT
import json, sys, itertools, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
def solve_mod(A, y, p):
    n = len(A[0]); M = [list(r) + [b] for r, b in zip(A, y)]
    r = 0
    for c in range(n):
        piv = next((i for i in range(r, len(M)) if M[i][c] % p), None)
        if piv is None: return None
        M[r], M[piv] = M[piv], M[r]; inv = pow(M[r][c], -1, p); M[r] = [v * inv % p for v in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c] % p:
                f = M[i][c]; M[i] = [(a - f * b) % p for a, b in zip(M[i], M[r])]
        r += 1
    return [M[i][n] for i in range(n)]
res = []
for t in j['tables']:
    p, rows = t['p'], t['rows']; best = {}
    for idx in itertools.combinations(range(len(rows)), 5):
        x = solve_mod([rows[i][:5] for i in idx], [rows[i][5] for i in idx], p)
        if x is None: continue
        ok = sum(sum(a * b for a, b in zip(r[:5], x)) % p == r[5] % p for r in rows)
        if ok >= len(rows) - 3: best[tuple(x)] = ok
    print(p, best); assert len(best) == 1
    res.append((p, list(best)[0]))
# CRT
M = 1; xs = [0] * 5
for p, x in res:
    for i in range(5):
        # combine xs[i] mod M with x[i] mod p
        k = ((x[i] - xs[i]) * pow(M, -1, p)) % p
        xs[i] += M * k
    M *= p
ans = ','.join(map(str, xs)); print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
