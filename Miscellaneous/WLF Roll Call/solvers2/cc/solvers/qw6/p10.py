import json, itertools, hashlib
from fractions import Fraction as F
j = json.load(open('work/pages/p10.json'))['evidence'][0]['json']
obs = [(F(x), F(y), F(X), F(Y)) for x, y, X, Y in j['control']]
ph = (F(j['photograph'][0]), F(j['photograph'][1]))
def rows(o):
    x, y, X, Y = o
    return [([x, y, 1, 0, 0, 0, -X * x, -X * y], 101 * X), ([0, 0, 0, x, y, 1, -Y * x, -Y * y], 101 * Y)]
def solve(A, b):
    n = len(A); M = [list(r) + [v] for r, v in zip(A, b)]
    for c in range(n):
        p = next((r for r in range(c, n) if M[r][c] != 0), None)
        if p is None: return None
        M[c], M[p] = M[p], M[c]
        iv = 1 / M[c][c]; M[c] = [v * iv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c]; M[r] = [a - f * bb for a, bb in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]
def apply(p, x, y):
    a, b, c, d, e, f, g, h = p; den = g * x + h * y + 101
    return None if den == 0 else ((a * x + b * y + c) / den, (d * x + e * y + f) / den)
best = None
for sub in itertools.combinations(range(len(obs)), 4):
    A = []; bb = []
    for i in sub:
        for r, v in rows(obs[i]): A.append(r); bb.append(v)
    p = solve(A, bb)
    if p is None: continue
    inl = [i for i, o in enumerate(obs) if apply(p, o[0], o[1]) == (o[2], o[3])]
    if best is None or len(inl) > len(best[1]): best = (p, inl)
p, inl = best
print('inliers', len(inl), 'outliers', [i for i in range(len(obs)) if i not in inl])
print([str(v) for v in p])
sols = [(x, y) for x in range(1, 12) for y in range(1, 12) if apply(p, F(x), F(y)) == ph]
print(sols)
for x, y in sols:
    print(hashlib.sha256(f'{x},{y}'.encode()).hexdigest() == j['answer_sha256'])
open('work/pages/a10.txt', 'w').write(f'{sols[0][0]},{sols[0][1]}')
