#!/usr/bin/env python3
"""
Stage 3: with the z columns known, solve S for every prime, rebuild the key, verify HMAC, decrypt flag.
Usage: python solve.py work/extracted/recovered_signal.json work/H_columns.json
"""
import json, sys, hashlib, hmac


def canonical_strain(values):
    sign = next((1 if v > 0 else -1 for v in values if v), 1)
    return [sign * v for v in values]


def solve_mod(X, Bcols, q):
    """Solve X theta = b for each column of B (X: n x m over F_q, n>m). Returns theta (m x C) or None if inconsistent/underdetermined."""
    n, m = len(X), len(X[0])
    C = len(Bcols)
    A = [X[i][:] + [Bcols[j][i] for j in range(C)] for i in range(n)]
    row = 0
    piv = []
    for col in range(m):
        p = next((k for k in range(row, n) if A[k][col] % q), None)
        if p is None:
            return None, "rank deficient"
        A[row], A[p] = A[p], A[row]
        inv = pow(A[row][col], -1, q)
        A[row] = [(v * inv) % q for v in A[row]]
        for k in range(n):
            if k != row and A[k][col] % q:
                f = A[k][col]
                A[k] = [(a - f * b) % q for a, b in zip(A[k], A[row])]
        piv.append(col)
        row += 1
    for k in range(row, n):
        if any(v % q for v in A[k][m:]):
            return None, "inconsistent"
    return [[A[i][m + j] for j in range(C)] for i in range(m)], "ok"


def main(sig, hcols):
    data = json.load(open(sig))
    Z = json.load(open(hcols))[0]                # 6 columns of 144 entries
    zcols = [canonical_strain(c) for c in Z]
    # H[t] = z + [z_i z_{i+1}] + [z0 z2 z4]  (column order of z matters only up to a basis change absorbed by E)
    H = []
    for t in range(144):
        z = [Z[j][t] for j in range(6)]
        H.append(z + [z[i] * z[(i + 1) % 6] for i in range(6)] + [z[0] * z[2] * z[4]])
    mats = []
    for q, rows in data["captures"]:
        X, Bc = [], [[] for _ in range(6)]
        for t, g, a, b in rows:
            gi = pow(g, -1, q)
            X.append([(x * gi) % q for x in a] + [h % q for h in H[t]])
            for j in range(6):
                Bc[j].append((b[j] * gi) % q)
        theta, status = solve_mod(X, Bc, q)
        print(f"q={q}: {status}")
        if theta is None:
            sys.exit(1)
        mats.append([theta[i] for i in range(38)])        # S: 38 x 6, entries in [0,q)
    strains = [canonical_strain([Z[j][t] for t in range(144)]) for j in range(6)]
    packed = json.dumps([mats, sorted(strains)], separators=(",", ":")).encode()
    key = hashlib.sha256(b"CORDYCEPS/2\x00" + packed).digest()
    nonce_h, ct_h, tag_h = data["transmission"]
    nonce, ct, tag = bytes.fromhex(nonce_h), bytes.fromhex(ct_h), bytes.fromhex(tag_h)
    ok = hmac.compare_digest(hmac.digest(key, b"verify\x00" + nonce + ct, "sha256"), tag)
    print("HMAC tag verifies:", ok)
    if not ok:
        sys.exit(2)
    stream = hashlib.shake_256(b"radio\x00" + key + nonce).digest(len(ct))
    print("FLAG:", bytes(a ^ b for a, b in zip(ct, stream)).decode())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
