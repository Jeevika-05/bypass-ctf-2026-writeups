#!/usr/bin/env python3
"""
Stage 2: from the 13 short lattice vectors (rank-13 sublattice of colspace(H)) recover the hidden
profile columns z_0..z_5 (each entry in -2..2) of H.

  1. V = 13 short vectors (entries ~2^88).  K = integer right kernel of V (rank 131, det = det(sat. lattice)
     which is tiny) computed with LLL on  [I | C*V^T].
  2. Sat = integer kernel of K  (rank 13, small entries) = saturation of span(V) = lattice containing the 13 columns of H.
  3. Enumerate short vectors of Sat, keep those with all entries in [-2,2] (z-column candidates),
     find 6 of them with  z_i*z_{i+1} (cyclic) and z0*z2*z4 (entrywise) inside Sat.

Usage (needs fpylll):  python3 recover_H.py work/short_vectors.json work/H_columns.json
"""
import json, sys, itertools
from fractions import Fraction
from fpylll import IntegerMatrix, LLL, GSO, Enumeration, EvaluatorStrategy

M = 144


def kernel_lattice(rows, n, C):
    """integer vectors y in Z^n with  sum_i y_i * rows_col... : rows is list of m vectors of length n;
    returns basis of {y in Z^n : <r, y> = 0 for all r in rows} via LLL."""
    m = len(rows)
    A = IntegerMatrix(n, n + m)
    for i in range(n):
        A[i, i] = 1
        for j in range(m):
            A[i, n + j] = C * rows[j][i]
    LLL.reduction(A)
    ker = []
    for i in range(A.nrows):
        if all(A[i, n + j] == 0 for j in range(m)):
            ker.append([int(A[i, c]) for c in range(n)])
    return ker


def in_span(basis, x):
    """Is integer vector x in the Z-lattice spanned by basis (rows, full row rank)? exact rational solve."""
    # solve  c * basis = x  over Q using Gaussian elimination on transposed system
    r = len(basis)
    n = len(x)
    # build augmented matrix  basis^T | x
    Mx = [[Fraction(basis[j][i]) for j in range(r)] + [Fraction(x[i])] for i in range(n)]
    row = 0
    piv = []
    for col in range(r):
        p = None
        for k in range(row, n):
            if Mx[k][col] != 0:
                p = k
                break
        if p is None:
            continue
        Mx[row], Mx[p] = Mx[p], Mx[row]
        inv = 1 / Mx[row][col]
        Mx[row] = [v * inv for v in Mx[row]]
        for k in range(n):
            if k != row and Mx[k][col] != 0:
                f = Mx[k][col]
                Mx[k] = [a - f * b for a, b in zip(Mx[k], Mx[row])]
        piv.append(col)
        row += 1
    for k in range(row, n):
        if Mx[k][r] != 0:
            return None
    c = [Fraction(0)] * r
    for k, col in enumerate(piv):
        c[col] = Mx[k][r]
    if all(v.denominator == 1 for v in c):
        return [int(v) for v in c]
    return None


def main(inp, out):
    V = json.load(open(inp))[:13]
    print("norm bits of V rows:", [(sum(x * x for x in v)).bit_length() // 2 for v in V])
    K = kernel_lattice(V, M, 1 << 160)
    print("kernel rank", len(K), "max |entry|", max(abs(x) for v in K for x in v))
    Sat = kernel_lattice(K, M, 1 << 40)
    print("saturation rank", len(Sat), "max |entry|", max(abs(x) for v in Sat for x in v))
    assert len(K) == 131 and len(Sat) == 13

    A = IntegerMatrix.from_matrix(Sat)
    LLL.reduction(A)
    Sat = [[int(A[i, j]) for j in range(M)] for i in range(13)]
    print("reduced Sat norms^2:", [sum(x * x for x in v) for v in Sat])

    # enumerate lattice vectors with norm^2 <= R2 and entries within [-2,2]
    R2 = 420
    G = GSO.Mat(A, float_type="mpfr" if False else "double")
    G.update_gso()
    enum = Enumeration(G, nr_solutions=200000, strategy=EvaluatorStrategy.BEST_N_SOLUTIONS)
    sols = enum.enumerate(0, 13, R2, 0)
    cands = []
    for dist, coeffs in sols:
        v = [sum(int(round(c)) * Sat[i][j] for i, c in enumerate(coeffs)) for j in range(M)]
        if any(v) and max(abs(x) for x in v) <= 2:
            # canonical sign
            s = next(x for x in v if x)
            if s < 0:
                v = [-x for x in v]
            cands.append(tuple(v))
    cands = sorted(set(cands))
    print("enumerated", len(sols), " candidates with entries in [-2,2]:", len(cands))

    def had(*vs):
        r = [1] * M
        for v in vs:
            r = [a * b for a, b in zip(r, v)]
        return r

    # adjacency: u*v in Sat
    edges = {}
    for i, u in enumerate(cands):
        for j, v in enumerate(cands):
            if i < j:
                if in_span(Sat, had(u, v)) is not None:
                    edges.setdefault(i, set()).add(j)
                    edges.setdefault(j, set()).add(i)
    print("pair-product edges:", sum(len(s) for s in edges.values()) // 2)

    # find 6-cycle z0..z5 (cyclic adjacency) with z0*z2*z4 in Sat
    found = []
    idx = list(range(len(cands)))
    for z0 in idx:
        for z1 in edges.get(z0, ()):
            for z2 in edges.get(z1, ()):
                if z2 in (z0, z1):
                    continue
                for z3 in edges.get(z2, ()):
                    if z3 in (z0, z1, z2):
                        continue
                    for z4 in edges.get(z3, ()):
                        if z4 in (z0, z1, z2, z3):
                            continue
                        for z5 in edges.get(z4, ()):
                            if z5 in (z0, z1, z2, z3, z4) or z0 not in edges.get(z5, ()):
                                continue
                            if in_span(Sat, had(cands[z0], cands[z2], cands[z4])) is not None:
                                found.append((z0, z1, z2, z3, z4, z5))
    print("6-cycles with triple product in lattice:", len(found))
    # dedupe by set of vectors
    uniq = {}
    for f in found:
        uniq.setdefault(frozenset(f), f)
    print("distinct vector sets:", len(uniq))
    sols_out = []
    for f in uniq.values():
        sols_out.append([list(cands[i]) for i in f])
    json.dump(sols_out, open(out, "w"))
    for f in list(uniq.values())[:3]:
        print("example z (first 12 rows):", [[cands[i][t] for i in f] for t in range(12)])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
