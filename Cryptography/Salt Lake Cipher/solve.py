"""Salt Lake Cipher: walk the chain of puzzle pages.

Usage: python -I solve.py   (run from this folder)
Each solved record's result keys the next page. Stops at the first puzzle
type without a solver and saves the page in work/.
"""
import hashlib
import hmac
import itertools
import json
import os
import random
import zlib
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def canon(x):
    return json.dumps(x, separators=(",", ":"), ensure_ascii=True).encode()


def xor_stream(key, nonce, data):
    out = bytearray()
    for c in range((len(data) + 31) // 32):
        out += hmac.new(key, nonce + c.to_bytes(4, "big"), hashlib.sha256).digest()
    return bytes(a ^ b for a, b in zip(data, out))


def open_page(result, page):
    pt = xor_stream(hashlib.sha256(canon(result)).digest(),
                    bytes.fromhex(page["nonce"]), bytes.fromhex(page["ciphertext"]))
    if hashlib.sha256(pt).hexdigest() != page["digest"]:
        return None
    return pt


# ---------- linear algebra mod p ----------
def nullspace(rows, n, p):
    rows = [r[:] for r in rows]
    piv = []
    r = 0
    for c in range(n):
        i = next((i for i in range(r, len(rows)) if rows[i][c] % p), None)
        if i is None:
            continue
        rows[r], rows[i] = rows[i], rows[r]
        inv = pow(rows[r][c], -1, p)
        rows[r] = [v * inv % p for v in rows[r]]
        for j in range(len(rows)):
            if j != r and rows[j][c] % p:
                f = rows[j][c]
                rows[j] = [(a - f * b) % p for a, b in zip(rows[j], rows[r])]
        piv.append(c)
        r += 1
    basis = []
    for free in (c for c in range(n) if c not in piv):
        v = [0] * n
        v[free] = 1
        for i, c in enumerate(piv):
            v[c] = -rows[i][free] % p
        basis.append(v)
    return basis


# ---------- puzzle solvers ----------
def common_conjugator(rec):
    obs = rec["observations"]
    p, pairs = obs["p"], obs["pairs"]
    n = len(pairs[0][0])

    def eqs(A, B):  # B*S - S*A = 0
        out = []
        for i in range(n):
            for j in range(n):
                row = [0] * (n * n)
                for k in range(n):
                    row[k * n + j] += B[i][k]
                    row[i * n + k] -= A[k][j]
                out.append([v % p for v in row])
        return out

    sols = []
    for sub in itertools.combinations(pairs, 5):
        ns = nullspace([e for A, B in sub for e in eqs(A, B)], n * n, p)
        if len(ns) == 1 and ns[0][0]:
            inv = pow(ns[0][0], -1, p)
            S = [v * inv % p for v in ns[0]]
            if nullspace([S[i * n:(i + 1) * n] for i in range(n)], n, p) == []:
                sols.append(S)
    assert len(sols) == 1, sols
    return sols[0]


def common_relabeling(rec):
    P, Q = rec["observations"]["P"], rec["observations"]["Q"]
    n = len(P[0])

    def propagate(S, todo):
        while todo:
            x = todo.pop()
            for Pi, Qi in zip(P, Q):
                y, v = Pi[x], Qi[S[x]]
                if y in S:
                    if S[y] != v:
                        return None
                elif v in S.values():
                    return None
                else:
                    S[y] = v
                    todo.append(y)
        return S

    def search(S):
        if len(S) == n:
            return [[S[i] for i in range(n)]]
        x = min(set(range(n)) - set(S))
        out = []
        for c in set(range(n)) - set(S.values()):
            T = propagate({**S, x: c}, [x])
            if T is not None:
                out += search(T)
        return out

    sols = search({})
    print("   solutions:", len(sols))
    return sols[0] if len(sols) == 1 else sols


# polynomials are constant-first coefficient lists
def padd(a, b, p):
    n = max(len(a), len(b))
    return [((a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0)) % p for i in range(n)]


def pmul(a, b, p):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] = (out[i + j] + x * y) % p
    return out


def pdivmod(a, b, p):
    a = a[:]
    q = [0] * max(len(a) - len(b) + 1, 1)
    inv = pow(b[-1], -1, p)
    for i in range(len(a) - len(b), -1, -1):
        q[i] = a[i + len(b) - 1] * inv % p
        for j, y in enumerate(b):
            a[i + j] = (a[i + j] - q[i] * y) % p
    return q, a[:len(b) - 1]


def peval(a, x, p):
    r = 0
    for c in reversed(a):
        r = (r * x + c) % p
    return r


def berlekamp_welch(samples, deg, errors, p):
    """Q(x) = y*E(x), E monic of degree `errors`."""
    nq = deg + errors + 1
    rows = []
    for x, y in samples:
        rows.append([pow(x, i, p) for i in range(nq)]
                    + [-y * pow(x, i, p) % p for i in range(errors + 1)])
    for v in nullspace(rows, nq + errors + 1, p):
        Q, E = v[:nq], v[nq:]
        while E and E[-1] == 0:
            E.pop()
        if not E:
            continue
        F, r = pdivmod(Q, E, p)
        if not any(r):
            return F[:deg + 1]
    return None


def composed_polynomial(rec):
    obs = rec["observations"]
    p, samples = obs["p"], obs["samples"]
    F = berlekamp_welch(samples, 15, 7, p)
    assert sum(peval(F, x, p) != y for x, y in samples) == 7
    g5 = F[15]
    inv = pow(5 * g5, -1, p)
    a = F[14] * inv % p                          # x^14: 5*g5*a
    b = (F[13] * inv - 2 * a * a) % p            # x^13: g5*(5b + 10a^2)
    h = [0, b, a, 1]
    g, cur = [], F
    for _ in range(6):
        cur, r = pdivmod(cur, h, p)
        assert not any(r[1:]), "not decomposable"
        g.append(r[0])
    return [h, g]


def solve_linear(rows, rhs, p):
    """Unique solution of rows*x = rhs, or None."""
    n = len(rows[0])
    ns = nullspace([r + [-v % p] for r, v in zip(rows, rhs)], n + 1, p)
    if len(ns) == 1 and ns[0][n]:
        inv = pow(ns[0][n], -1, p)
        return [v * inv % p for v in ns[0][:n]]
    return None


def damaged_hermite(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]
    found = []
    for sub in itertools.combinations(data, len(data) - 3):
        rows, rhs = [], []
        for x, y, d in sub:
            rows.append([pow(x, i, p) for i in range(12)])
            rhs.append(y)
            rows.append([i * pow(x, i - 1, p) % p if i else 0 for i in range(12)])
            rhs.append(d)
        v = solve_linear(rows, rhs, p)
        if v is not None and v not in found:
            found.append(v)
    assert len(found) == 1, found
    return found[0]


def spectral_register(rec):
    obs = rec["observations"]
    p, t = obs["p"], obs["traces"]
    n = len(t)
    e = [1]
    for k in range(1, n + 1):                    # Newton identities
        s = sum((-1) ** (i - 1) * e[k - i] * t[i - 1] for i in range(1, k + 1))
        e.append(s * pow(k, -1, p) % p)
    poly = [(-1) ** (n - i) * e[n - i] % p for i in range(n + 1)]
    roots = [x for x in range(1, 20000) if peval(poly, x, p) == 0]
    assert len(roots) == n, roots
    return roots


def sqrt_mod(a, p):
    """Both square roots mod a prime (Tonelli-Shanks)."""
    a %= p
    if a == 0:
        return [0]
    if pow(a, (p - 1) // 2, p) != 1:
        return []
    q, s = p - 1, 0
    while q % 2 == 0:
        q, s = q // 2, s + 1
    z = next(z for z in range(2, p) if pow(z, (p - 1) // 2, p) == p - 1)
    m, c, t, r = s, pow(z, q, p), pow(a, q, p), pow(a, (q + 1) // 2, p)
    while t != 1:
        i, u = 0, t
        while u != 1:
            u, i = u * u % p, i + 1
        b = pow(c, 1 << (m - i - 1), p)
        m, c = i, b * b % p
        t, r = t * c % p, r * b % p
    return sorted({r, p - r})


def crt(residues, moduli):
    x, m = 0, 1
    for r, p in zip(residues, moduli):
        x += m * ((r - x) * pow(m, -1, p) % p)
        m *= p
    return x % m


def signed_residue(rec):
    obs = rec["observations"]
    ps = [p for p, _ in obs["rows"]]
    found = [N for combo in itertools.product(*[sqrt_mod(v, p) for p, v in obs["rows"]])
             for N in [crt(combo, ps)] if N % obs["check_modulus"] == obs["check"]]
    assert len(found) == 1, found
    return found[0]


def dlog(g, y, p, order):
    """Baby-step giant-step: smallest x with g^x = y mod p."""
    m = int(order ** 0.5) + 1
    baby, e = {}, 1
    for j in range(m):
        baby.setdefault(e, j)
        e = e * g % p
    step, cur = pow(g, -m, p), y % p
    for i in range(m + 1):
        if cur in baby:
            return i * m + baby[cur]
        cur = cur * step % p
    return None


def cyclic_field(rec):
    obs = rec["observations"]
    p, g = obs["p"], obs["g"]
    xs = [dlog(g, y, p, p - 1) for y in obs["witnesses"]]
    assert all(pow(g, x, p) == y for x, y in zip(xs, obs["witnesses"]))
    return xs


def noncommuting(rec):
    obs = rec["observations"]
    p, A, B, C = (obs[k] for k in "pABC")
    n, m = len(A), len(B)
    rows, rhs = [], []
    for i in range(n):
        for j in range(m):
            row = [0] * (n * m)
            for k in range(n):
                row[k * m + j] += A[i][k]
            for k in range(m):
                row[i * m + k] -= B[k][j]
            rows.append([v % p for v in row])
            rhs.append(C[i][j])
    x = solve_linear(rows, rhs, p)
    assert x is not None
    return x


def mat_mul(A, B, p):
    return [[sum(a * b for a, b in zip(r, c)) % p for c in zip(*B)] for r in A]


def mat_pow(A, e, p):
    R = [[int(i == j) for j in range(len(A))] for i in range(len(A))]
    while e:
        if e & 1:
            R = mat_mul(R, A, p)
        A = mat_mul(A, A, p)
        e >>= 1
    return R


def projective_iteration(rec):
    obs = rec["observations"]
    p, probes = obs["p"], obs["probes"]
    hom = lambda x: (1, 0) if x == p else (x, 1)

    def row(x, y):
        (x1, x2), (y1, y2) = hom(x), hom(y)
        return [x1 * y2 % p, x2 * y2 % p, -x1 * y1 % p, -x2 * y1 % p]

    found = []
    for tri in itertools.combinations(probes, 3):
        ns = nullspace([row(*t) for t in tri], 4, p)
        if len(ns) != 1:
            continue
        a, b, c, d = ns[0]
        if (a * d - b * c) % p == 0:
            continue
        inv = pow(next(v for v in ns[0] if v), -1, p)
        m = [v * inv % p for v in ns[0]]
        if sum(sum(u * v for u, v in zip(row(*pr), m)) % p == 0 for pr in probes) == 10 and m not in found:
            found.append(m)
    assert len(found) == 1, found
    a, b, c, d = found[0]
    M = mat_pow([[a, b], [c, d]], obs["steps"], p)
    out = []
    for t in obs["target"]:
        x1, x2 = hom(t)
        u, v = (M[0][0] * x1 + M[0][1] * x2) % p, (M[1][0] * x1 + M[1][1] * x2) % p
        out.append(u * pow(v, -1, p) % p if v else p)
    return out


def ec_add(P, Q, a, p):
    if P is None:
        return Q
    if Q is None:
        return P
    if P[0] == Q[0] and (P[1] + Q[1]) % p == 0:
        return None
    if P == Q:
        lam = (3 * P[0] * P[0] + a) * pow(2 * P[1], -1, p) % p
    else:
        lam = (Q[1] - P[1]) * pow(Q[0] - P[0], -1, p) % p
    x = (lam * lam - P[0] - Q[0]) % p
    return (x, (lam * (P[0] - x) - P[1]) % p)


def curve_witness(rec):
    obs = rec["observations"]
    p, a, G = obs["p"], obs["a"], tuple(obs["G"])
    table, cur = {None: 0}, None
    for k in range(1, 16000):
        cur = ec_add(cur, G, a, p)
        table.setdefault(cur, k)
    return [table[None if P is None else tuple(P)] for P in obs["points"]]


def trim(a):
    a = list(a)
    while a and a[-1] == 0:
        a.pop()
    return a


def pgcd(a, b, p):
    a, b = trim(a), trim(b)
    while b:
        a, b = b, trim(pdivmod(a, b, p)[1]) if len(a) >= len(b) else a
    inv = pow(a[-1], -1, p)
    return [v * inv % p for v in a]


def common_factor(rec):
    obs = rec["observations"]
    return pgcd(obs["A"], obs["B"], obs["p"])


def rref(rows, p):
    rows = [[v % p for v in r] for r in rows]
    r = 0
    for c in range(len(rows[0]) if rows else 0):
        i = next((i for i in range(r, len(rows)) if rows[i][c]), None)
        if i is None:
            continue
        rows[r], rows[i] = rows[i], rows[r]
        inv = pow(rows[r][c], -1, p)
        rows[r] = [v * inv % p for v in rows[r]]
        for j in range(len(rows)):
            if j != r and rows[j][c]:
                f = rows[j][c]
                rows[j] = [(a - f * b) % p for a, b in zip(rows[j], rows[r])]
        r += 1
    return rows[:r]


def common_subspace(rec):
    obs = rec["observations"]
    p, L, R = obs["p"], obs["left"], obs["right"]
    n = len(L[0])
    Z = rref([r + r for r in L] + [r + [0] * n for r in R], p)   # Zassenhaus
    return rref([r[n:] for r in Z if not any(r[:n])], p)


def det_mod(M, p):
    M = [[v % p for v in r] for r in M]
    d = 1
    for c in range(len(M)):
        i = next((i for i in range(c, len(M)) if M[i][c]), None)
        if i is None:
            return 0
        if i != c:
            M[c], M[i] = M[i], M[c]
            d = -d
        d = d * M[c][c] % p
        inv = pow(M[c][c], -1, p)
        for j in range(c + 1, len(M)):
            f = M[j][c] * inv % p
            M[j] = [(a - f * b) % p for a, b in zip(M[j], M[c])]
    return d % p


def rank_one(rec):
    """X rank one => det(M+X) = det M + sum(X[i][j] * cofactor(M)[i][j])."""
    obs = rec["observations"]
    p, probes = obs["p"], obs["probes"]
    n = len(probes[0][0])
    rows, rhs = [], []
    for M, d in probes:
        row = []
        for i in range(n):
            for j in range(n):
                minor = [r[:j] + r[j + 1:] for k, r in enumerate(M) if k != i]
                row.append((-1) ** (i + j) * det_mod(minor, p) % p)
        rows.append(row)
        rhs.append((d - det_mod(M, p)) % p)
    x = solve_linear(rows, rhs, p)
    assert x is not None, "inconsistent or underdetermined (%d probes)" % len(probes)
    return x


def quadratic_extension(rec):
    obs = rec["observations"]
    p, d, data = obs["p"], obs["d"], obs["rows"]
    mul = lambda u, v: ((u[0] * v[0] + d * u[1] * v[1]) % p, (u[0] * v[1] + u[1] * v[0]) % p)
    eqs = []
    for x, y in data:
        row0, row1, pw = [], [], (1, 0)
        for _ in range(7):                        # c_k = a_k + b_k*w
            row0 += [pw[0], d * pw[1] % p]
            row1 += [pw[1], pw[0]]
            pw = mul(pw, x)
        eqs.append(((row0, y[0]), (row1, y[1])))
    found = []
    for sub in itertools.combinations(eqs, len(eqs) - 3):
        v = solve_linear([r for e in sub for r, _ in e], [t for e in sub for _, t in e], p)
        if v is not None and v not in found:
            found.append(v)
    assert len(found) == 1, found
    v = found[0]
    return [[v[2 * i], v[2 * i + 1]] for i in range(7)]


def quotient_ring(rec):
    obs = rec["observations"]
    p, A, B = obs["p"], obs["A"], obs["B"]
    mod = [p - 1, p - 1] + [0] * 15 + [1]          # t^17 - t - 1
    cols = []
    for i in range(17):
        r = pdivmod([0] * i + A, mod, p)[1]
        cols.append(r)
    x = solve_linear([list(r) for r in zip(*cols)], B, p)
    assert x is not None
    return x


def rational_derivative(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]

    def eqs(x, y, d):
        xp = lambda i: pow(x, i, p)
        dx = lambda i: i * pow(x, i - 1, p) % p if i else 0
        return [[xp(i) for i in range(5)] + [-y * xp(j) % p for j in range(4)],
                [dx(i) for i in range(5)] + [-(d * xp(j) + y * dx(j)) % p for j in range(4)]]

    for sub in itertools.combinations(data, 5):
        ns = nullspace([e for r in sub for e in eqs(*r)], 9, p)
        if len(ns) != 1 or not ns[0][5]:
            continue
        inv = pow(ns[0][5], -1, p)
        v = [c * inv % p for c in ns[0]]
        good = sum(all(sum(a * b for a, b in zip(e, v)) % p == 0 for e in eqs(*r)) for r in data)
        if good >= 16:
            return [v[:5], v[5:]]


def projective_plane(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]

    def eqs(s, t):                                 # t x (H s) = 0
        out = []
        for i, j in ((0, 1), (0, 2), (1, 2)):
            row = [0] * 9
            for k in range(3):
                row[3 * j + k] += t[i] * s[k]
                row[3 * i + k] -= t[j] * s[k]
            out.append([v % p for v in row])
        return out

    rng = random.Random(0)
    need = len(data) - 7
    for _ in range(20000):
        ns = nullspace([e for r in rng.sample(data, 4) for e in eqs(*r)], 9, p)
        if len(ns) != 1 or not ns[0][8]:
            continue
        inv = pow(ns[0][8], -1, p)
        h = [c * inv % p for c in ns[0]]
        if det_mod([h[0:3], h[3:6], h[6:9]], p) and sum(
                all(sum(a * b for a, b in zip(e, h)) % p == 0 for e in eqs(*r)) for r in data) >= need:
            return h


def formal_inverse(rec):
    obs = rec["observations"]
    p, F, n = obs["p"], obs["F"], obs["truncation"]
    inv = pow(F[1], -1, p)
    G = [0] * n
    for k in range(1, n):
        acc, pw = [0] * n, [1] + [0] * (n - 1)
        for c in F:                               # F(G) mod t^n
            acc = padd(acc, [c * v for v in pw], p)
            pw = pmul(pw, G, p)[:n]
        G[k] = (G[k] + (int(k == 1) - acc[k]) * inv) % p
    return G


def matrix_root(rec):
    obs = rec["observations"]
    p, M, ev = obs["p"], obs["M"], obs["eigenvalues"]
    n = len(M)
    out = [[0] * n for _ in range(n)]
    for lam in ev:                                # Lagrange projectors
        P = [[int(i == j) for j in range(n)] for i in range(n)]
        for mu in ev:
            if mu != lam:
                inv = pow(lam - mu, -1, p)
                P = mat_mul(P, [[(M[i][j] - mu * (i == j)) * inv % p for j in range(n)] for i in range(n)], p)
        r = sqrt_mod(lam, p)[0]
        out = [[(out[i][j] + r * P[i][j]) % p for j in range(n)] for i in range(n)]
    assert mat_mul(out, out, p) == [[v % p for v in row] for row in M]
    return [v for row in out for v in row]


def anonymous_sums(rec):
    """Smallest unexplained sum is always minimum + next integer."""
    obs = rec["observations"]
    left = Counter(obs["pair_sums"])
    xs = [obs["minimum"]]
    while +left:
        x = min(+left) - xs[0]
        for y in xs:
            left[x + y] -= 1
            assert left[x + y] >= 0
        xs.append(x)
    assert len(xs) == 9 and xs[-1] == obs["maximum"] and sum(xs) == obs["total"]
    return xs


def opposed_action(rec):
    obs = rec["observations"]
    p, A, B, U, V = (obs[k] for k in "pABUV")
    n = len(A)
    rows, rhs = [], []
    for L, R, T in ((A, B, U), (B, A, V)):        # L X R = T
        for i in range(n):
            for j in range(n):
                rows.append([L[i][k] * R[l][j] % p for k in range(n) for l in range(n)])
                rhs.append(T[i][j])
    x = solve_linear(rows, rhs, p)
    assert x is not None
    return x


def cyclic_intersect(rec):
    rows = rec["observations"]["rows"]
    res = [dlog(g, w, p, q) % q for p, q, g, w in rows]
    qs = [q for _, q, _, _ in rows]
    N = crt(res, qs)
    assert all(pow(g, N, p) == w for p, q, g, w in rows)
    return N


def irreducible_factors(rec):
    obs = rec["observations"]
    p, F = obs["p"], obs["polynomial"]
    out = [[c, b, 1] for c in range(p) for b in range(p)
           if all((x * x + b * x + c) % p for x in range(p))
           and not any(pdivmod(F, [c, b, 1], p)[1])]
    assert len(out) == 7, out
    return sorted(out)


def coupled_polynomial(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]
    A = solve_linear([[pow(x, i, p) for i in range(8)] for x, _, _ in data],
                     [a for _, a, _ in data], p)
    C = berlekamp_welch([(x, c) for x, _, c in data], 7, 6, p)
    idx, val = obs["B_anchor"]
    k = (C[idx] - val) * pow(A[idx], -1, p) % p
    return [k, A, [(c - k * a) % p for c, a in zip(C, A)]]


def interpolate(points, p):
    xs = [x for x, _ in points]
    return solve_linear([[pow(x, i, p) for i in range(len(xs))] for x in xs],
                        [y for _, y in points], p)


def triplet_sampler(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]
    e1, e2, e3 = (berlekamp_welch([(r[0], r[k]) for r in data], 3 * k, 4, p) for k in (1, 2, 3))
    cubic = lambda r, x: (r ** 3 - peval(e1, x, p) * r * r + peval(e2, x, p) * r - peval(e3, x, p)) % p
    good = [r[0] for r in data if r[0] and all(peval(e, r[0], p) == r[k]
            for k, e in enumerate((e1, e2, e3), 1))]
    consts = [r for r in range(p) if cubic(r, 0) == 0]
    assert len(consts) == 3
    pts = good[:3]
    opts = [[r for r in range(p) if cubic(r, x) == 0] for x in pts]
    out = []
    for c in consts:
        fits = []
        for ys in itertools.product(*opts):
            f = interpolate([(0, c)] + list(zip(pts, ys)), p)
            if all(cubic(peval(f, x, p), x) == 0 for x in range(p)) and f not in fits:
                fits.append(f)
        assert len(fits) == 1, fits
        out.append(fits[0])
    return out


def translated_coefficients(rec):
    obs = rec["observations"]
    p, P, Q = obs["p"], obs["P"], obs["Q"]
    found = [s for s in range(p)
             if all(peval(Q, t, p) == peval(P, (t + s) % p, p) for t in range(p))]
    assert len(found) == 1, found
    s = found[0]
    return [s, peval(P, s, p), peval(P, 2 * s % p, p), peval(Q, 1, p)]


def divisor_residue(rec):
    obs = rec["observations"]
    p, F, Q, R = (obs[k] for k in "pFQR")
    roots = [x for x in range(p) if peval(F, x, p) == 0 and peval(Q, x, p) == peval(R, x, p)]
    assert len(roots) == 4, roots
    G = [1]
    for r in roots:
        G = pmul(G, [-r % p, 1], p)
    return G


def matrix_observers(rec):
    obs = rec["observations"]
    p, A, B, C, D = (obs[k] for k in "pABCD")
    n = len(A)
    idx = list(itertools.product(range(n), range(n)))
    exact = [[C[i][k] if l == j else 0 for k, l in idx] + [D[i][j]] for i, j in idx]
    noisy = [[A[i][k] * A[l][j] % p for k, l in idx] + [B[i][j]] for i, j in idx]
    base = rref(exact, p)
    rng = random.Random(0)
    for _ in range(100000):
        order = rng.sample(noisy, len(noisy))
        sys_ = base
        for row in order:                          # add rows until X is fixed
            new = rref(sys_ + [row], p)
            if any(not any(r[:-1]) and r[-1] for r in new):
                break                              # picked a false entry
            sys_ = new
            if len(sys_) == n * n:
                break
        if len(sys_) != n * n or any(not any(r[:-1]) for r in sys_):
            continue
        x = [r[-1] for r in sys_]
        good = sum((sum(a * b for a, b in zip(r[:-1], x)) - r[-1]) % p == 0 for r in noisy)
        if good == len(noisy) - 7:
            X = [x[i * n:(i + 1) * n] for i in range(n)]
            assert mat_mul(C, X, p) == D
            return X


def weighted_relabeling(rec):
    obs = rec["observations"]
    p, A, B = (obs[k] for k in "pAB")
    n = len(A)
    found = []
    for perm in itertools.permutations(range(n)):
        if any(A[perm[i]][perm[i]] != B[i][i] for i in range(n)):
            continue
        a = [[A[i][j] for j in perm] for i in perm]
        # B[i][j]*w[j] = w[i]*a[i][j]
        rows = [[(B[i][j] * (k == j) - a[i][j] * (k == i)) % p for k in range(n)]
                for i in range(n) for j in range(n)]
        ns = nullspace(rows, n, p)
        if len(ns) == 1 and all(ns[0]):
            inv = pow(ns[0][0], -1, p)
            found.append([list(perm), [v * inv % p for v in ns[0]]])
    assert len(found) == 1, found
    return found[0]


def affine_sampler(rec):
    obs = rec["observations"]
    p, data, x1 = obs["p"], obs["rows"], obs["first_relabel"]
    F = solve_linear([[pow(x, i, p) for i in range(4)] for x, _, _ in data],
                     [v for _, v, _ in data], p)
    found = []
    for a in range(1, p):
        b = (x1 - a * data[0][0]) % p
        if all(peval(F, a * x + b, p) == w for x, _, w in data):
            found.append([a, b, F])
    assert len(found) == 1, found
    return found[0]


def projective_deck(rec):
    obs = rec["observations"]
    x = solve_linear(obs["rows"], obs["right"], obs["p"])
    assert x is not None
    return x


def scratched_strip(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]
    F = berlekamp_welch(data, 7, 6, p)
    bad = [i for i, (x, y) in enumerate(data) if peval(F, x, p) != y]
    assert len(bad) == 6, bad
    return [F, bad]


def subset_moment(rec):
    obs = rec["observations"]
    p, items = obs["p"], obs["items"]
    found = [list(c) for c in itertools.combinations(range(len(items)), 5)
             if all(sum(pow(items[i], k, p) for i in c) % p == m
                    for k, m in enumerate(obs["moments"], 1))]
    assert len(found) == 1, found
    return found[0]


def circular_convolution(rec):
    obs = rec["observations"]
    p, h, y = obs["p"], obs["h"], obs["y"]
    n = len(h)
    x = solve_linear([[h[(i - j) % n] for j in range(n)] for i in range(n)], y, p)
    assert x is not None
    return x


def sparse_moment(rec):
    obs = rec["observations"]
    p, m, n = obs["p"], obs["moments"], obs["support_size"]
    c = solve_linear([m[k:k + n] for k in range(n)], [-m[k + n] % p for k in range(n)], p)
    xs = [x for x in range(p) if peval(c + [1], x, p) == 0]          # Prony locator
    assert len(xs) == n, xs
    w = solve_linear([[pow(x, k, p) for x in xs] for k in range(n)], m[:n], p)
    return sorted([x, v] for x, v in zip(xs, w))


def dynamical_matrix(rec):
    obs = rec["observations"]
    p, v = obs["p"], obs["states"]
    out = []
    for i in range(len(v[0])):
        row = solve_linear(v[:-1], [s[i] for s in v[1:]], p)
        assert row is not None
        out += row
    return out


def quadratic_pair(rec):
    obs = rec["observations"]
    p, S, T, A0 = obs["p"], obs["S"], obs["T"], obs["A0"]
    D = padd(pmul(S, S, p), [-4 * v for v in T], p)     # (A-B)^2
    e = [(2 * A0 - S[0]) % p]
    assert e[0], "zero constant term"
    for k in range(1, len(S)):
        acc = sum(e[i] * e[k - i] for i in range(1, k))
        e.append((D[k] - acc) * pow(2 * e[0], -1, p) % p)
    half = pow(2, -1, p)
    A = [(s + d) * half % p for s, d in zip(S, e)]
    B = [(s - a) % p for s, a in zip(S, A)]
    assert trim(pmul(A, B, p)) == trim(T)
    return [A, B]


def dilated_coefficients(rec):
    obs = rec["observations"]
    p, P, Q = obs["p"], obs["P"], obs["Q"]
    found = [s for s in range(p)
             if all(Q[k] == P[k] * pow(s, k, p) % p for k in range(len(P)))]
    assert len(found) == 1, found
    s = found[0]
    return [s, [peval(P, s * i % p, p) for i in range(1, 8)]]


def interpolation_functional(rec):
    obs = rec["observations"]
    p, t = obs["p"], obs["t"]
    F = interpolate(list(enumerate(obs["values"])), p)
    dF = [i * c % p for i, c in enumerate(F)][1:]
    return [peval(F, t, p), peval(dF, t, p), sum(w * c for w, c in zip(obs["weights"], F)) % p]


def sylvester(rec):
    obs = rec["observations"]
    p = obs["p"]
    x = noncommuting({"observations": {**obs, "B": [[-v % p for v in r] for r in obs["B"]]}})
    n, m = len(obs["A"]), len(obs["B"])
    return [x[i * m:(i + 1) * m] for i in range(n)]


def symmetric_transport(rec):
    obs = rec["observations"]
    p, A, out = obs["p"], obs["A"], obs["output"]
    D = mat_mul(A, [list(c) for c in zip(*A)], p)
    v = solve_linear(D, out, p)
    assert v is not None
    return [v, sum(a * b for a, b in zip(v, out)) % p]


def shuffled_abscissa(rec):
    obs = rec["observations"]
    p, data = obs["p"], obs["rows"]
    (x0, y0), (x1, y1) = obs["anchors"]
    b = (y1 - y0) * pow(x1 - x0, -1, p) % p
    a = (y0 - b * x0) % p
    F = solve_linear([[pow(x, i, p) for i in range(7)] for x, _, _ in data],
                     [v for _, v, _ in data], p)
    assert all(peval(F, a + b * x, p) == w for x, _, w in data)
    return [a, b, [peval(F, a + b * q, p) for q in obs["query"]]]


def pairwise_balance(rec):
    obs = rec["observations"]
    n = obs["positions"]
    x = solve_linear([[int(k == i) + int(k == j) for k in range(n)] for i, j, _ in obs["rows"]],
                     [v for _, _, v in obs["rows"]], obs["p"])
    assert x is not None
    return x


def rank_one_residual(rec):
    obs = rec["observations"]
    p, A, B, D = (obs[k] for k in "pABD")
    R = [[(d - c) % p for d, c in zip(rd, rc)] for rd, rc in zip(D, mat_mul(A, B, p))]
    v = R[0]
    j = next(j for j, x in enumerate(v) if x)
    u = [row[j] * pow(v[j], -1, p) % p for row in R]
    assert all(R[i][k] == u[i] * v[k] % p for i in range(len(u)) for k in range(len(v)))
    return [u, v]


SOLVERS = {"Rank-one residual fingerprint": rank_one_residual,
           "Pairwise field balance": pairwise_balance,
           "Shuffled abscissa check": shuffled_abscissa,
           "Symmetric transport": symmetric_transport,
           "Sylvester matrix ledger": sylvester,
           "Interpolation functional": interpolation_functional,
           "Dilated coefficient register": dilated_coefficients,
           "Quadratic polynomial pair": quadratic_pair,
           "Unknown linear dynamical matrix": dynamical_matrix,
           "Sparse moment ledger": sparse_moment,
           "Circular convolution field": circular_convolution,
           "Subset moment seal": subset_moment,
           "Scratched evaluation strip": scratched_strip,
           "Projective equation deck": projective_deck,
           "Affine sampler relabeling": affine_sampler,
           "Weighted relabeling": weighted_relabeling,
           "Different matrix observers": matrix_observers,
           "Divisor residue": divisor_residue,
           "Translated coefficient register": translated_coefficients,
           "Triplet symmetric sampler": triplet_sampler,
           "Coupled polynomial observation": coupled_polynomial,
           "Irreducible factor register": irreducible_factors,
           "Intersecting cyclic witnesses": cyclic_intersect,
           "Opposed matrix action": opposed_action,
           "Anonymous sum multiset": anonymous_sums,
           "Specified matrix root": matrix_root,
           "Formal inverse": formal_inverse,
           "Projective plane calibration": projective_plane,
           "Rational derivative tape": rational_derivative,
           "Quotient-ring parcel": quotient_ring,
           "Quadratic extension table": quadratic_extension,
           "Unknown rank-one perturbation": rank_one,
           "Common subspace": common_subspace,
           "Common monic factor": common_factor,
           "Curve witness": curve_witness,
           "Projective iteration": projective_iteration,
           "Noncommuting register": noncommuting,
           "Cyclic field witness": cyclic_field,
           "Signed residue register": signed_residue,
           "Spectral register": spectral_register,
           "Damaged Hermite tape": damaged_hermite,
           "Composed polynomial": composed_polynomial,
           "Common conjugator": common_conjugator,
           "Common relabeling": common_relabeling}


def main():
    with open(os.path.join(HERE, "work", "Salt_Lake_Cipher.json"), encoding="utf-8") as f:
        data = json.load(f)
    rec = data["first_experiment"]
    pages = data["sealed_experiments"]
    os.makedirs(os.path.join(HERE, "work", "pages"), exist_ok=True)
    for idx in range(len(pages) + 1):
        solver = SOLVERS.get(rec["record"])
        if solver is None:
            print("NO SOLVER for", rec["id"], rec["record"])
            print(json.dumps({k: v for k, v in rec.items() if k != "observations"}, indent=1))
            print(json.dumps(rec.get("observations"))[:1500])
            return
        result = solver(rec)
        print(rec["id"], rec["record"], "->", str(result)[:100])
        if idx == len(pages):
            break
        pt = open_page(result, pages[idx])
        assert pt is not None, "wrong result for " + rec["id"]
        with open(os.path.join(HERE, "work", "pages", "%02d.txt" % pages[idx]["number"]), "wb") as f:
            f.write(pt)
        try:
            rec = json.loads(pt)
        except ValueError:
            break
    token = pt.decode("ascii")
    print("ARCHIVE TOKEN:", token)
    arc = data["sealed_archive"]
    import base64
    d = arc["descriptor"]
    blob = base64.b64decode(arc["data"])
    out = zlib.decompress(xor_stream(hashlib.sha256(token.encode()).digest(),
                                     bytes.fromhex(d["nonce"]), blob))
    print("sha256 ok:", hashlib.sha256(out).hexdigest() == d["sha256"])
    with open(os.path.join(HERE, "work", "restored_archive.json"), "wb") as f:
        f.write(out)


if __name__ == "__main__":
    main()
