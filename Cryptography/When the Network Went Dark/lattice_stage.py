#!/usr/bin/env python3
"""
Stage 1 of the solver: multi-prime lattice that exposes the hidden profile matrix H.

Math (see NOTES.md step 3):
  b_t = a_t S + g_t (H_t E)   (mod q)       with  a' = a/g , b' = b/g :   b' = a' S + H E
  U_q = colspace [a' | b']  (44-dim in F_q^132)  contains  H E  (6 dim part of colspace(H)).
  Integer vectors x = H c with c mod q in colspace(E_q) for every prime satisfy  x mod q in U_q.
  => they lie in L = { x in Z^144 : x mod q_i in U_{q_i}  for all i }.
  L has rank 144, det prod(q)^88, while this planted rank-13 sublattice is much shorter
  than the Gaussian heuristic of L, so LLL/BKZ puts it in the first 13 basis vectors.

Usage (needs fpylll):  python3 lattice_stage.py <recovered_signal.json> <out.json>
"""
import json, sys, math, time
import numpy as np
from fpylll import IntegerMatrix, LLL, BKZ

M = 144


def rref_mod(A, p):
    """Row-reduce a copy of A (r x c, int64) mod p. Returns (R, pivots)."""
    A = A.copy() % p
    r, c = A.shape
    piv = []
    row = 0
    for col in range(c):
        if row >= r:
            break
        nz = np.nonzero(A[row:, col])[0]
        if len(nz) == 0:
            continue
        k = row + nz[0]
        if k != row:
            A[[row, k]] = A[[k, row]]
        inv = pow(int(A[row, col]), -1, p)
        A[row] = (A[row] * inv) % p
        for rr in range(r):
            if rr != row and A[rr, col]:
                A[rr] = (A[rr] - A[rr, col] * A[row]) % p
        piv.append(col)
        row += 1
    return A[:row], piv


def parity_checks(rows, q):
    """88 x 144 matrix P over F_q: x in U_q  <=>  P x = 0 (omitted rows have zero columns)."""
    ts = [r[0] for r in rows]
    n = len(rows)
    Np = np.zeros((n, 44), dtype=np.int64)
    for k, (t, g, a, b) in enumerate(rows):
        gi = pow(g, -1, q)
        Np[k, :38] = [(x * gi) % q for x in a]
        Np[k, 38:] = [(x * gi) % q for x in b]
    # left nullspace of Np: m with m^T Np = 0  <=> nullspace of Np^T (44 x n)
    R, piv = rref_mod(Np.T.copy(), q)
    assert len(piv) == 44, f"rank {len(piv)} != 44 for q={q}"
    free = [c for c in range(n) if c not in set(piv)]
    P = np.zeros((len(free), M), dtype=np.int64)
    for i, f in enumerate(free):
        m = np.zeros(n, dtype=np.int64)
        m[f] = 1
        for rr, pc in enumerate(piv):
            m[pc] = (-R[rr, f]) % q
        for k in range(n):
            P[i, ts[k]] = m[k]
    return P


def to_im(rows_):
    return IntegerMatrix.from_matrix(rows_)


def im_to_list(A):
    return [[int(A[i, j]) for j in range(A.ncols)] for i in range(A.nrows)]


def lognorm(v):
    return math.log2(math.sqrt(sum(x * x for x in v)) or 1)


def main(path, out):
    data = json.load(open(path))
    caps = data["captures"]
    B = [[1 if i == j else 0 for j in range(M)] for i in range(M)]
    t0 = time.time()
    for idx, (q, rows) in enumerate(caps):
        P = parity_checks(rows, q)                      # 88 x 144
        Bq = np.array([[x % q for x in r] for r in B], dtype=np.int64)  # 144 x 144
        Mq = (P @ Bq.T) % q                              # 88 x 144 (acts on coordinates y: x = y B)
        R, piv = rref_mod(Mq, q)
        assert len(piv) == 88, (q, len(piv))
        free = [c for c in range(M) if c not in set(piv)]
        Y = []
        for f in free:
            y = [0] * M
            y[f] = 1
            for rr, pc in enumerate(piv):
                y[pc] = int((-R[rr, f]) % q)
            Y.append(y)
        for pc in piv:
            y = [0] * M
            y[pc] = q
            Y.append(y)
        Bo = np.array(B, dtype=object)
        Bn = (np.array(Y, dtype=object) @ Bo).tolist()
        A = to_im(Bn)
        LLL.reduction(A)
        B = im_to_list(A)
        ns = sorted(lognorm(v) for v in B)
        print(f"after prime #{idx+1} q={q}: log2|b| first 16 = {[round(x,1) for x in ns[:16]]}  ...  "
              f"median {ns[len(ns)//2]:.1f}  ({time.time()-t0:.0f}s)", flush=True)
    B.sort(key=lambda v: sum(x * x for x in v))
    ns = [lognorm(v) for v in B]
    print("final log2 norms (first 24):", [round(x, 1) for x in ns[:24]], flush=True)
    json.dump(B[:40], open(out, "w"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
