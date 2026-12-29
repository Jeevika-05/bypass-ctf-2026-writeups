import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
P = j['p']; n = 17
def solve(A, b):
    m = len(A); M = [r[:] + [v] for r, v in zip(A, b)]; row = 0; piv = []
    for c in range(len(A[0])):
        p = next((r for r in range(row, m) if M[r][c] % P), None)
        if p is None: continue
        M[row], M[p] = M[p], M[row]; iv = pow(M[row][c], -1, P); M[row] = [v * iv % P for v in M[row]]
        for r in range(m):
            if r != row and M[r][c] % P:
                f = M[r][c]; M[r] = [(a - f * bb) % P for a, bb in zip(M[r], M[row])]
        piv.append(c); row += 1
    if any(all(v % P == 0 for v in r[:-1]) and r[-1] % P for r in M): return None
    if len(piv) < len(A[0]): return None
    return [M[i][-1] for i in range(len(piv))]
for variant in ('conv', 'corr'):
    A = []; b = []
    for x, y in j['probes']:
        for k in range(n):
            if variant == 'conv': A.append([x[(k - t) % n] for t in range(n)])    # y[k] = sum_t x[k-t] h[t]
            else: A.append([x[(k + t) % n] for t in range(n)])
            b.append(y[k])
    h = solve(A, b)
    print(variant, 'solved' if h else 'inconsistent')
    if not h: continue
    out = []
    for y in j['target']:
        Mx = [[(h[(k - i) % n] if variant == 'conv' else h[(i - k) % n]) for i in range(n)] for k in range(n)]  # y = Mx @ x
        x = solve(Mx, y); out += x
    data = bytes(out).rstrip(b'\0'); print(data)
    if hashlib.sha256(data).hexdigest() == j['answer_sha256']:
        open(sys.argv[2], 'w').write(data.decode()); print('OK')
        break
