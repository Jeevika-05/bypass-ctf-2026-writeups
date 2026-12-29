import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, json, math, random, pickle
sys.path.insert(0, HERE)
from jet_spec import K, P, DEGREE
from sympy import Poly, symbols, GF
D = DEGREE
Z, O = K(0), K(1)

def inv(a): return pow(a % P, -1, P)

def moments(coeffs):
    m = {}
    for a, b, c in coeffs:
        m[a, b] = c * inv(math.comb(D, a) * math.comb(D-a, b)) % P
    return m

def monos(d):
    return [(a, b) for tot in range(d+1) for a in range(tot+1) for b in [tot-a]]

def nullspace_mod(M, ncols):
    # M list of rows (lists mod P); returns basis of right kernel
    M = [r[:] for r in M]
    piv = []; r = 0
    for c in range(ncols):
        p = None
        for i in range(r, len(M)):
            if M[i][c] % P: p = i; break
        if p is None: continue
        M[r], M[p] = M[p], M[r]
        iv = inv(M[r][c]); M[r] = [x*iv % P for x in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c]:
                f = M[i][c]; M[i] = [(x - f*y) % P for x, y in zip(M[i], M[r])]
        piv.append(c); r += 1
        if r == len(M): break
    free = [c for c in range(ncols) if c not in piv]
    basis = []
    for f in free:
        v = [0]*ncols; v[f] = 1
        for i, c in enumerate(piv): v[c] = (-M[i][f]) % P
        basis.append(v)
    return basis, piv

def solve_mod(A, B):
    # solve A X = B, A square invertible mod P; B list of columns? use rows form
    n = len(A)
    M = [A[i][:] + B[i][:] for i in range(n)]
    for c in range(n):
        p = next(i for i in range(c, n) if M[i][c] % P)
        M[c], M[p] = M[p], M[c]
        iv = inv(M[c][c]); M[c] = [x*iv % P for x in M[c]]
        for i in range(n):
            if i != c and M[i][c]:
                f = M[i][c]; M[i] = [(x - f*y) % P for x, y in zip(M[i], M[c])]
    return [row[n:] for row in M]

def matvec(M, v): return [sum(a*b for a, b in zip(r, v)) % P for r in M]

def kpoly_trim(p):
    while p and not p[-1]: p.pop()
    return p

def kpoly_mod(a, b):
    a = a[:]; ib = b[-1].inverse()
    while len(a) >= len(b) and a:
        f = a[-1]*ib; sh = len(a)-len(b)
        for i, c in enumerate(b): a[sh+i] = a[sh+i] - f*c
        kpoly_trim(a)
    return a

def kpoly_gcd(a, b):
    a = kpoly_trim(a[:]); b = kpoly_trim(b[:])
    while b: a, b = b, kpoly_mod(a, b)
    return a

def ksqrt_fp(a):  # sqrt of a in F_p as K element
    a %= P
    s = pow(a, (P+1)//4, P)
    if s*s % P == a: return K(s)
    s = pow((-a) % P, (P+1)//4, P)
    assert s*s % P == (-a) % P
    return K(0, s)

def decompose(coeffs, verbose=True):
    m = moments(coeffs)
    rows = monos(12); cols = monos(13)
    H = [[m[(r[0]+c[0], r[1]+c[1])] for c in cols] for r in rows]
    ker, piv = nullspace_mod(H, len(cols))
    rank = len(piv)
    if verbose: print('rank', rank, 'kernel dim', len(ker))
    # kernel polys g = {(a,b): coef}
    gs = [{cols[i]: v[i] for i in range(len(cols)) if v[i]} for v in ker]
    # basis B for multiplication matrices from 91x91 symmetric hankel
    mons12 = monos(12)
    H12 = [[m[(r[0]+c[0], r[1]+c[1])] for c in mons12] for r in mons12]
    _, piv12 = nullspace_mod(H12, len(mons12))
    B = [mons12[i] for i in piv12]
    n = len(B)
    H0 = [[m[(r[0]+c[0], r[1]+c[1])] for c in B] for r in B]
    Hx = [[m[(r[0]+c[0]+1, r[1]+c[1])] for c in B] for r in B]
    Mx_cols = solve_mod(H0, Hx)   # H0^{-1} Hx
    Mx = Mx_cols
    # minimal polynomial via Krylov
    v = [random.randrange(P) for _ in range(n)]
    kry = [v]
    for _ in range(n): kry.append(matvec(Mx, kry[-1]))
    # find dependency: solve sum c_j kry[j] = 0
    Mat = [[kry[j][i] for j in range(n+1)] for i in range(n)]
    dep, _ = nullspace_mod(Mat, n+1)
    c = dep[0]
    # trim to minimal: take lowest-degree dependency
    deg = max(i for i, x in enumerate(c) if x)
    f = [x*inv(c[deg]) % P for x in c[:deg+1]]  # low->high
    if verbose: print('minpoly degree', deg)
    X = symbols('X')
    fp = Poly(list(reversed(f)), X, modulus=P)
    g = fp.gcd(fp.diff(X))
    rad = fp.quo(g)
    if verbose: print('radical degree', rad.degree())
    fl = rad.factor_list()[1]
    xs = []
    for fac, e in fl:
        co = [int(x) % P for x in fac.all_coeffs()]
        if len(co) == 2:
            xs.append(K((-co[1]*inv(co[0])) % P))
        elif len(co) == 3:
            a_, b_, c_ = co
            d = (b_*b_ - 4*a_*c_) % P
            sq = ksqrt_fp(d)
            ia = inv(2*a_)
            xs.append((K(-b_) + sq)*ia); xs.append((K(-b_) - sq)*ia)
        else:
            raise ValueError('bad factor degree %d' % (len(co)-1))
    if verbose: print('x-roots', len(xs))
    pts = []
    for x0 in xs:
        polys = []
        for gp in gs[:6]:
            by = {}
            xp = {}
            for (a, b), cf in gp.items():
                if a not in xp: xp[a] = x0**a
                by[b] = by.get(b, Z) + xp[a]*cf
            polys.append(kpoly_trim([by.get(i, Z) for i in range(14)]))
        gg = polys[0]
        for q in polys[1:]: gg = kpoly_gcd(gg, q)
        assert len(gg) == 2, len(gg)
        y0 = -gg[0]/gg[1]
        # slope & curvature from several g
        res = set()
        for gp in gs[:10]:
            gx = gy = gxx = gxy = gyy = Z
            for (a, b), cf in gp.items():
                cf = K(cf)
                xa = x0**a if a else O; yb = y0**b if b else O
                gx += cf*a*(x0**(a-1) if a>1 else (O if a==1 else Z))*yb if a else Z
                gy += cf*b*(y0**(b-1) if b>1 else (O if b==1 else Z))*xa if b else Z
                if a>=2: gxx += cf*a*(a-1)*(x0**(a-2) if a>2 else O)*yb
                if b>=2: gyy += cf*b*(b-1)*(y0**(b-2) if b>2 else O)*xa
                if a>=1 and b>=1:
                    gxy += cf*a*b*(x0**(a-1) if a>1 else O)*(y0**(b-1) if b>1 else O)
            if not gy: continue
            s = -gx/gy
            k = -(gxx*inv(2) + s*gxy + s*s*gyy*inv(2))/gy
            res.add((s, k))
        assert len(res) == 1, len(res)
        s, k = res.pop()
        pts.append((x0, y0, s, k))
    return pts
