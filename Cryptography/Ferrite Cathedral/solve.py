#!/usr/bin/env python3
"""Ferrite Cathedral, stage 1: recover the dispatch from the FC9 instrument data.
usage: python solve.py [Ferrite_Cathedral.json]"""
import itertools, json, sys, zlib

P = 65539
inv = lambda a: pow(a % P, -1, P)


def gauss(M, ncols):
    """Solve augmented system mod P; free variables = 0. None if inconsistent."""
    M = [r[:] for r in M]
    piv, k = [], 0
    for c in range(ncols):
        s = next((i for i in range(k, len(M)) if M[i][c]), None)
        if s is None:
            continue
        M[k], M[s] = M[s], M[k]
        f = inv(M[k][c])
        M[k] = [v * f % P for v in M[k]]
        for i in range(len(M)):
            if i != k and M[i][c]:
                g = M[i][c]
                M[i] = [(a - g * b) % P for a, b in zip(M[i], M[k])]
        piv.append(c)
        k += 1
    if any(M[i][ncols] for i in range(k, len(M))):
        return None
    sol = [0] * ncols
    for i, c in enumerate(piv):
        sol[c] = M[i][ncols]
    return sol


def ev(C, x):
    r = 0
    for c in reversed(C):
        r = (r * x + c) % P
    return r


def divide(num, den):
    num, q = num[:], [0] * (len(num) - len(den) + 1)
    f = inv(den[-1])
    for i in range(len(q) - 1, -1, -1):
        q[i] = num[i + len(den) - 1] * f % P
        for j, d in enumerate(den):
            num[i + j] = (num[i + j] - q[i] * d) % P
    return q, any(num)


def berlekamp_welch(pts, deg):
    """Polynomial of degree <= deg agreeing with all but e of the points."""
    for e in range((len(pts) - deg - 1) // 2, -1, -1):
        nq = deg + e + 1
        M = []
        for x, y in pts:
            row = [pow(x, i, P) for i in range(nq)]                 # Q(x)
            row += [-y * pow(x, i, P) % P for i in range(e)]        # -y E(x)
            row.append(y * pow(x, e, P) % P)                        # E is monic
            M.append(row)
        sol = gauss(M, nq + e)
        if sol is None:
            continue
        F, rem = divide(sol[:nq], sol[nq:] + [1])
        if rem:
            continue
        bad = sum(ev(F, x) != y for x, y in pts)
        if bad <= e:
            return F, bad
    raise ValueError("decoding failed")


def poly_sqrt(D):
    """Square root of a polynomial mod P (P = 3 mod 4)."""
    D = D[:]
    while D and not D[-1]:
        D.pop()
    n = (len(D) - 1) // 2
    R = [0] * (n + 1)
    R[n] = pow(D[-1], (P + 1) // 4, P)
    for k in range(1, n + 1):
        known = sum(R[i] * R[2 * n - k - i] for i in range(n - k + 1, n)) % P
        R[n - k] = (D[2 * n - k] - known) * inv(2 * R[n]) % P
    square = [sum(R[i] * R[t - i] for i in range(n + 1) if 0 <= t - i <= n) % P for t in range(2 * n + 1)]
    assert square == D, "discriminant is not a square"
    return R


def split(S, Pr, deg):
    """u, v with u + v = S and u * v = Pr (roots of z^2 - S z + Pr)."""
    D = [-4 * c % P for c in Pr]
    for i in range(len(S)):
        for j in range(len(S)):
            D[i + j] = (D[i + j] + S[i] * S[j]) % P
    R = poly_sqrt(D)
    R += [0] * (deg + 1 - len(R))
    half = inv(2)
    return [(s + r) * half % P for s, r in zip(S, R)], [(s - r) * half % P for s, r in zip(S, R)]


def unpack(pairs):
    """Try every factor order until the u16be length/CRC32 framing checks out."""
    choices = []
    for u, v in pairs:
        choices.append([(u, v), (v, u)])
    for pick in itertools.product(*choices):
        polys = [f for pair in pick for f in pair]
        for order in itertools.permutations(range(len(polys))):
            for step in (1, -1):
                coeffs = [c for i in order for c in polys[i][::step]]
                if max(coeffs) > 0xFFFF:
                    continue
                blob = b"".join(c.to_bytes(2, "big") for c in coeffs)
                n = int.from_bytes(blob[:2], "big")
                body, crc = blob[2:2 + n], blob[2 + n:6 + n]
                if len(crc) == 4 and zlib.crc32(body) == int.from_bytes(crc, "big"):
                    return body, order, step
    raise ValueError("no ordering passes the CRC")


def fit_export(cal):
    """y = m*export + c and tag = a*x + b, ignoring faulty calibration rows."""
    def best(pairs):
        out = (0, 0, 0)
        for (u1, v1), (u2, v2) in itertools.combinations(pairs, 2):
            if u1 == u2:
                continue
            m = (v1 - v2) * inv(u1 - u2) % P
            c = (v1 - m * u1) % P
            n = sum((m * u + c - v) % P == 0 for u, v in pairs)
            if n > out[0]:
                out = (n, m, c)
        return out
    return best([(e, y) for x, t, y, e in cal]), best([(x, t) for x, t, y, e in cal])


def main(path):
    data = json.load(open(path))
    for si, stream in enumerate(data["streams"]):
        (n1, m, c), (n2, a, b) = fit_export(stream["calibration"])
        print(f"stream {si}: y = {m}*export + {c} ({n1}/13)   tag = {a}*x + {b} ({n2}/13)")
        S, Pr = [], []
        for tag, es, ep in stream["samples"]:
            x = (tag - b) * inv(a) % P
            S.append((x, (m * es + c) % P))
            Pr.append((x, (m * ep + c) % P))
        d = data["degree"]
        Sp, bad_s = berlekamp_welch(S, d)
        Pp, bad_p = berlekamp_welch(Pr, 2 * d)
        print(f"  sum poly ({bad_s} bad samples):", Sp)
        print(f"  product poly ({bad_p} bad samples):", Pp)
        yield Sp, Pp


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "Ferrite_Cathedral.json"
    deg = json.load(open(path))["degree"]
    body, order, step = unpack([split(S, Pr, deg) for S, Pr in main(path)])
    print("factor order", order, "coefficient step", step)
    print("DISPATCH:", body)
    open("dispatch.bin", "wb").write(body)
