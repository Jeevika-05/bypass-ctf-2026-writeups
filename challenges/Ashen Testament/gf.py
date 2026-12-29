"""Small GF(p) helpers: linear solve, Berlekamp-Welch, polynomial square root."""
def solve(M, p):
    """rows [a0..an-1, rhs]; returns one solution (free vars 0) or None if inconsistent."""
    M = [[v % p for v in r] for r in M]; n = len(M[0]) - 1; piv = []; rank = 0
    for c in range(n):
        i = next((i for i in range(rank, len(M)) if M[i][c]), None)
        if i is None: continue
        M[rank], M[i] = M[i], M[rank]; inv = pow(M[rank][c], -1, p); M[rank] = [v*inv % p for v in M[rank]]
        for k in range(len(M)):
            if k != rank and M[k][c]:
                f = M[k][c]; M[k] = [(a - f*b) % p for a, b in zip(M[k], M[rank])]
        piv.append(c); rank += 1
    if any(M[i][n] for i in range(rank, len(M))): return None
    x = [0]*n
    for i, c in enumerate(piv): x[c] = M[i][n]
    return x
def ev(c, x, p):
    r = 0
    for a in reversed(c): r = (r*x + a) % p
    return r
def divmod_poly(a, b, p):
    a = a[:]; q = [0]*max(1, len(a) - len(b) + 1); inv = pow(b[-1], -1, p)
    for i in range(len(a) - len(b), -1, -1):
        q[i] = a[i + len(b) - 1]*inv % p
        for k, v in enumerate(b): a[i+k] = (a[i+k] - q[i]*v) % p
    return q, a[:len(b)-1]
def welch(pts, deg, errs, p):
    """coefficients (constant first) of the degree<=deg polynomial through all but <=errs points."""
    for e in range(errs, -1, -1):
        rows = []
        for x, y in pts:
            rows.append([pow(x, i, p) for i in range(deg + e + 1)] + [-y*pow(x, i, p) % p for i in range(e)] + [y*pow(x, e, p) % p])
        s = solve(rows, p)
        if s is None: continue
        q, E = s[:deg+e+1], s[deg+e+1:] + [1]
        f, rem = divmod_poly(q, E, p)
        if not any(rem) and sum(ev(f, x, p) != y for x, y in pts) <= errs:
            return (f + [0]*(deg+1))[:deg+1]
    return None
def sqrt_poly(D, p):
    D = D[:]
    while D and not D[-1]: D.pop()
    n = (len(D) - 1) // 2
    lead = next(r for r in range(p) if r*r % p == D[-1])
    R = [0]*n + [lead]; inv = pow(2*lead, -1, p)
    for k in range(n - 1, -1, -1):
        cross = sum(R[i]*R[n+k-i] for i in range(k + 1, n)) % p
        R[k] = (D[n+k] - cross)*inv % p
    return R

def trim(a):
    a = a[:]
    while a and not a[-1]: a.pop()
    return a
def gcd_poly(a, b, p):
    a, b = trim(a), trim(b)
    while b:
        a, b = b, trim(divmod_poly(a, b, p)[1]) if len(a) >= len(b) else a
    inv = pow(a[-1], -1, p)
    return [v*inv % p for v in a]
