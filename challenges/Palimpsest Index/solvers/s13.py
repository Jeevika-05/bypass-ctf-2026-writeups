"""Solvers for record 13 puzzle types."""
import json


def solve_mod(rows, p):
    """Gaussian elimination of augmented rows mod p; free variables become 0."""
    rows = [list(r) for r in rows]
    n = len(rows[0]) - 1
    pivots, rank = [], 0
    for c in range(n):
        piv = next((r for r in range(rank, len(rows)) if rows[r][c] % p), None)
        if piv is None:
            continue
        rows[rank], rows[piv] = rows[piv], rows[rank]
        inv = pow(rows[rank][c], -1, p)
        rows[rank] = [v * inv % p for v in rows[rank]]
        for r in range(len(rows)):
            if r != rank and rows[r][c]:
                f = rows[r][c]
                rows[r] = [(a - f * b) % p for a, b in zip(rows[r], rows[rank])]
        pivots.append(c)
        rank += 1
    assert not any(r[-1] for r in rows[rank:]), "inconsistent"
    out = [0] * n
    for i, c in enumerate(pivots):
        out[c] = rows[i][-1]
    return out


def numbered_shares(header, files):
    d = json.loads(files["observations.json"])
    p = d["p"]
    lookup = {((x * x + 17 * x + 9) % p, (x ** 3 + 3 * x) % p): x for x in range(1, 101)}
    points = [(lookup[a, b], c) for a, b, c in d["shares"]]
    degree, errors = 11, 9
    # Berlekamp-Welch: Q(x) = y*E(x), E monic of degree `errors`
    q_terms = degree + errors + 1
    rows = [[pow(x, i, p) for i in range(q_terms)]
            + [-y * pow(x, i, p) % p for i in range(errors)]
            + [y * pow(x, errors, p) % p] for x, y in points]
    sol = solve_mod(rows, p)
    quotient, locator = sol[:q_terms], sol[q_terms:] + [1]
    coeffs = [0] * (degree + 1)
    for i in range(degree, -1, -1):
        coeffs[i] = quotient[i + errors]
        for j, e in enumerate(locator):
            quotient[i + j] = (quotient[i + j] - coeffs[i] * e) % p
    assert not any(quotient), "locator does not divide"
    return ",".join(map(str, coeffs))


def mixed_radix(header, files):
    d = json.loads(files["observations.json"])
    bases = d["bases"]

    def digits(v):
        out = []
        for b in bases:
            v, r = divmod(v, b)
            out.append(r)
        return out

    probes = [(digits(v), seen) for v, seen in d["probes"]]
    source = []  # exported position j holds digit source[j]
    for j in range(len(bases)):
        hits = [i for i in range(len(bases)) if all(dg[i] == seen[j] for dg, seen in probes)]
        assert len(hits) == 1, (j, hits)
        source.append(hits[0])
    plain = [0] * len(bases)
    for j, i in enumerate(source):
        plain[i] = d["target"][j]
    value, scale = 0, 1
    for digit, base in zip(plain, bases):
        value += digit * scale
        scale *= base
    return str(value)


SOLVERS = {"Numbered Shares": numbered_shares, "Mixed Radix": mixed_radix}
