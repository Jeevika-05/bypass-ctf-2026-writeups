"""Obsidian Lattice: recover two hidden polynomials per stream from noisy (sum, product) exports."""
import json, zlib, random, itertools, struct, sys

d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'Obsidian_Lattice.json'))
p = 65539
deg = d['degree']
assert sum((a*b + c - r) % p == 0 for a, b, c, r in d['bench']) >= 15

def solve_linear(rows, rhs):
    """any solution of rows*v = rhs (mod p), or None"""
    m = [list(r) + [b] for r, b in zip(rows, rhs)]
    n = len(rows[0]); piv = []; rk = 0
    for c in range(n):
        s = next((i for i in range(rk, len(m)) if m[i][c]), None)
        if s is None: continue
        m[rk], m[s] = m[s], m[rk]; inv = pow(m[rk][c], -1, p)
        m[rk] = [v*inv % p for v in m[rk]]
        for i in range(len(m)):
            if i != rk and m[i][c]:
                m[i] = [(x - m[i][c]*y) % p for x, y in zip(m[i], m[rk])]
        piv.append(c); rk += 1
    if any(m[i][-1] for i in range(rk, len(m))): return None
    v = [0]*n
    for i, c in enumerate(piv): v[c] = m[i][-1]
    return v

def ev(poly, x):
    r = 0
    for c in reversed(poly): r = (r*x + c) % p
    return r

def divide(num, den):
    num = num[:]; q = [0]*(len(num) - len(den) + 1)
    for i in range(len(q) - 1, -1, -1):
        q[i] = num[i + len(den) - 1] * pow(den[-1], -1, p) % p
        for j, c in enumerate(den):
            num[i+j] = (num[i+j] - q[i]*c) % p
    return q, num

def berlekamp_welch(pts, k):
    """polynomial with k coefficients agreeing with all but e of the points"""
    for e in range((len(pts) - k)//2, -1, -1):
        rows = [[pow(x, j, p) for j in range(k + e)] + [-y*pow(x, j, p) % p for j in range(e)] for x, y in pts]
        v = solve_linear(rows, [y*pow(x, e, p) % p for x, y in pts])
        if v is None: continue
        q, rem = divide(v[:k+e], v[k+e:] + [1])
        if not any(rem) and sum(ev(q, x) != y for x, y in pts) <= e:
            return q
    return None

def affine_export(cal):
    """export = a*y + b, chosen by majority over calibration rows"""
    best = None
    for r1, r2 in itertools.combinations(cal, 2):
        if r1[2] == r2[2]: continue
        a = (r1[3] - r2[3]) * pow(r1[2] - r2[2], -1, p) % p
        b = (r1[3] - a*r1[2]) % p
        n = sum((a*r[2] + b - r[3]) % p == 0 for r in cal)
        if best is None or n > best[0]: best = (n, a, b)
    return best

def affine_fit(pairs):
    """v = a*u + b, chosen by majority over (u, v) pairs"""
    return affine_export([[0, 0, u, v] for u, v in pairs])

def sqrt_mod(n):
    if n == 0: return 0
    if pow(n, (p-1)//2, p) != 1: return None
    q, s = p - 1, 0
    while not q & 1: q //= 2; s += 1
    z = 2
    while pow(z, (p-1)//2, p) != p - 1: z += 1
    m, c, t, r = s, pow(z, q, p), pow(n, q, p), pow(n, (q+1)//2, p)
    while t != 1:
        i, u = 0, t
        while u != 1: u = u*u % p; i += 1
        b = pow(c, 1 << (m-i-1), p)
        m, c, t, r = i, b*b % p, t*b*b % p, r*b % p
    return r

def unpack(polys):
    """the four roots carry one record: try their orders until the CRC-32 matches"""
    for order in itertools.permutations(range(len(polys))):
        coeffs = [c for i in order for c in polys[i]]
        if any(c > 0xffff for c in coeffs): return None
        raw = b''.join(struct.pack('>H', c) for c in coeffs)
        n = struct.unpack('>H', raw[:2])[0]
        if n + 6 > len(raw): continue
        body, crc = raw[2:2+n], struct.unpack('>I', raw[2+n:6+n])[0]
        if zlib.crc32(body) == crc or zlib.crc32(raw[:2+n]) == crc:
            print('  CRC ok, root order', order)
            return body
    return None

roots = []
for si, s in enumerate(d['streams']):
    n, a, b = affine_export(s['calibration'])
    inv = pow(a, -1, p)
    print(f'stream {si}: export = {a}*y + {b} ({n}/{len(s["calibration"])} calibration rows)')
    # tags are not the evaluation points: calibration shows tag = ta*x + tb
    tn, ta, tb = affine_fit([(r[0], r[1]) for r in s['calibration']])
    tinv = pow(ta, -1, p)
    print(f'  tag = {ta}*x + {tb} ({tn}/{len(s["calibration"])} calibration rows)')
    S_pts = [((t - tb)*tinv % p, (es - b)*inv % p) for t, es, _ in s['samples']]
    R_pts = [((t - tb)*tinv % p, (ep - b)*inv % p) for t, _, ep in s['samples']]
    S = berlekamp_welch(S_pts, deg + 1)
    R = berlekamp_welch(R_pts, 2*deg + 1)
    assert S and R, (S, R)
    print('  bad samples: sum', sum(ev(S, x) != y for x, y in S_pts), 'product', sum(ev(R, x) != y for x, y in R_pts))
    # (P-Q)^2 = S^2 - 4R : take the polynomial square root
    disc = [0]*(2*deg + 1)
    for i, x in enumerate(S):
        for j, y in enumerate(S): disc[i+j] = (disc[i+j] + x*y) % p
    disc = [(x - 4*y) % p for x, y in zip(disc, R)]
    top = max(i for i, c in enumerate(disc) if c)
    h = top // 2
    D = [0]*(deg + 1)
    D[h] = sqrt_mod(disc[top])
    for k in range(1, h + 1):
        known = sum(D[i]*D[top-k-i] for i in range(h-k+1, h) if 0 <= top-k-i <= deg) % p
        D[h-k] = (disc[top-k] - known) * pow(2*D[h], -1, p) % p
    half = (p + 1)//2
    for sign in (1, -1):
        P = [(x + sign*y)*half % p for x, y in zip(S, D)]
        roots.append(P)
        print('  root', b''.join(struct.pack('>I', c)[2:] for c in P))
dispatch = unpack(roots)
assert dispatch, 'no root order gives a valid CRC'
print('dispatch:', dispatch.decode())
import os
os.makedirs('work', exist_ok=True)
open('work/dispatch.txt', 'wb').write(dispatch)
