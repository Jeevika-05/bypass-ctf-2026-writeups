import json, hashlib, collections
j = json.load(open('work/pages/p20.json'))['evidence'][0]['json']
P = j['p']; xs = dict(j['lane_calibration'])
print(xs)
def solve_mod(A, b):
    n = len(A[0]); M = [r[:] + [v] for r, v in zip(A, b)]; row = 0; piv = []
    for c in range(n):
        p = next((r for r in range(row, len(M)) if M[r][c] % P), None)
        if p is None: return None
        M[row], M[p] = M[p], M[row]; iv = pow(M[row][c], -1, P); M[row] = [v * iv % P for v in M[row]]
        for r in range(len(M)):
            if r != row and M[r][c] % P:
                f = M[r][c]; M[r] = [(a - f * bb) % P for a, bb in zip(M[r], M[row])]
        row += 1
    if any(all(v % P == 0 for v in r[:n]) and r[n] % P for r in M): return None  # inconsistent
    return [M[i][n] for i in range(n)]
st = collections.defaultdict(list)
for s, lane, v in j['packets']: st[s].append((xs[lane], v))
blocks = []
for s in sorted(st):
    pts = st[s]; A = [[pow(x, k, P) for k in range(6)] for x, _ in pts]
    co = solve_mod(A, [v for _, v in pts])
    print(s, len(pts), co); blocks.append(co)
for name, f in (('asc', lambda c: c), ('desc', lambda c: c[::-1])):
    ans = ''.join(chr(v) for c in blocks for v in f(c)) if all(v < 128 for c in blocks for v in c) else None
    print(name, ans, ans and hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
    if ans and hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256']: open('work/pages/a20.txt', 'w').write(ans)
