"""Half a key: recover p from its high bits (Coppersmith / Howgrave-Graham).
Pure Python 3, no third-party packages. Run from the challenge folder."""
import json
from fractions import Fraction

d = json.load(open("leak.json"))
N, e = d["N"], d["e"]
a, k = d["p_high_bits_known"], d["unknown_bits"]
X = 1 << k


def lll(B):
    """Exact integer LLL (Cohen, Algorithm 2.6.7), delta = 3/4."""
    b = [row[:] for row in B]
    n = len(b)
    dot = lambda u, v: sum(x * y for x, y in zip(u, v))
    D = [1] + [0] * n
    L = [[0] * n for _ in range(n)]

    def red(i, j):
        if 2 * abs(L[i][j]) <= D[j + 1]:
            return
        q = (2 * L[i][j] + D[j + 1]) // (2 * D[j + 1])
        b[i] = [x - q * y for x, y in zip(b[i], b[j])]
        L[i][j] -= q * D[j + 1]
        for t in range(j):
            L[i][t] -= q * L[j][t]

    i, kmax = 1, 0
    D[1] = dot(b[0], b[0])
    while i < n:
        if i > kmax:
            kmax = i
            for j in range(i + 1):
                u = dot(b[i], b[j])
                for t in range(j):
                    u = (D[t + 1] * u - L[i][t] * L[j][t]) // D[t]
                if j < i:
                    L[i][j] = u
                else:
                    D[i + 1] = u
        red(i, i - 1)
        lam = L[i][i - 1]
        if 4 * D[i + 1] * D[i - 1] < 3 * D[i] ** 2 - 4 * lam ** 2:
            b[i], b[i - 1] = b[i - 1], b[i]
            for j in range(i - 1):
                L[i][j], L[i - 1][j] = L[i - 1][j], L[i][j]
            Bn = (D[i - 1] * D[i + 1] + lam ** 2) // D[i]
            for t in range(i + 1, kmax + 1):
                old = L[t][i]
                L[t][i] = (D[i + 1] * L[t][i - 1] - lam * old) // D[i]
                L[t][i - 1] = (Bn * old + lam * L[t][i]) // D[i + 1]
            D[i] = Bn
            i = max(1, i - 1)
        else:
            for j in range(i - 2, -1, -1):
                red(i, j)
            i += 1
    return b


def mul(u, v):
    r = [0] * (len(u) + len(v) - 1)
    for i, x in enumerate(u):
        for j, y in enumerate(v):
            r[i + j] += x * y
    return r


def ev(poly, x):
    r = 0
    for c in reversed(poly):
        r = r * x + c
    return r


def small_root(poly):
    """Root of poly in [0, X): isolate via sign changes of the derivative chain."""
    def roots(p):
        if len(p) < 2:
            return []
        crit = roots([i * c for i, c in enumerate(p)][1:])
        pts = sorted(set([0, X] + [c for x in crit for c in (x, x + 1) if 0 <= c <= X]))
        out = []
        for lo, hi in zip(pts, pts[1:]):
            flo, fhi = ev(p, lo), ev(p, hi)
            if flo == 0:
                out.append(lo)
            if flo * fhi < 0:
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    if (ev(p, mid) < 0) == (flo < 0):
                        lo = mid
                    else:
                        hi = mid
                out += [lo, hi]
        return out
    return roots(poly)


def factor(m):
    f = [a, 1]                       # f(x) = a + x, f(x0) = 0 mod p
    rows, fp = [], [1]
    for i in range(m):               # N^(m-i) * f^i
        rows.append([c * N ** (m - i) for c in fp])
        fp = mul(fp, f)
    for i in range(m):               # x^i * f^m
        rows.append([0] * i + fp)
    n = 2 * m
    M = [[(r[j] if j < len(r) else 0) * X ** j for j in range(n)] for r in rows]
    for v in lll(M)[:2]:
        h = [v[j] // X ** j for j in range(n)]
        for x in small_root(h):
            p = a + x
            if 1 < p < N and N % p == 0:
                return p


for m in range(4, 10):
    p = factor(m)
    print("m =", m, "->", "factored" if p else "no root")
    if p:
        break
q = N // p
assert p * q == N
dk = pow(e, -1, (p - 1) * (q - 1))
print("p =", p)
print("q =", q)
print("d =", dk)
ct = bytes.fromhex(d["flag_ciphertext"])


# AES-128-CTR, key = first 16 bytes of p, counter block starts at 0
def xt(a): return ((a << 1) ^ (0x1b if a & 0x80 else 0)) & 0xff
def mk_sbox():
    s, p, q = [0] * 256, 1, 1
    rot = lambda x, n: ((x << n) | (x >> (8 - n))) & 0xff
    while True:
        p = p ^ xt(p)
        q ^= (q << 1) & 0xff; q ^= (q << 2) & 0xff; q ^= (q << 4) & 0xff
        if q & 0x80: q ^= 0x09
        s[p] = q ^ rot(q, 1) ^ rot(q, 2) ^ rot(q, 3) ^ rot(q, 4) ^ 0x63
        if p == 1: break
    s[0] = 0x63
    return s
S = mk_sbox()

def expand(key):
    nk = len(key) // 4; w = [list(key[4*i:4*i+4]) for i in range(nk)]; rc = 1
    for i in range(nk, 4 * (nk + 7)):
        t = w[-1][:]
        if i % nk == 0:
            t = [S[x] for x in t[1:] + t[:1]]; t[0] ^= rc; rc = xt(rc)
        elif nk > 6 and i % nk == 4:
            t = [S[x] for x in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [sum(w[i:i+4], []) for i in range(0, len(w), 4)]

def enc(rk, block):
    s = [a ^ b for a, b in zip(block, rk[0])]
    for r in range(1, len(rk)):
        s = [S[x] for x in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]
        if r < len(rk) - 1:
            n = []
            for c in range(0, 16, 4):
                a = s[c:c+4]; t = a[0] ^ a[1] ^ a[2] ^ a[3]
                n += [a[i] ^ t ^ xt(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = n
        s = [a ^ b for a, b in zip(s, rk[r])]
    return bytes(s)
assert enc(expand(bytes(range(16))), bytes.fromhex("00112233445566778899aabbccddeeff")).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"

rk = expand(p.to_bytes(64, "big")[:16])
ks = b"".join(enc(rk, i.to_bytes(16, "big")) for i in range(len(ct) // 16 + 1))
print(bytes(a ^ b for a, b in zip(ct, ks)).decode())
