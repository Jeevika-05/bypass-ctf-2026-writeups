"""Note 14: fractional-linear map over F257 with 9 false calibration pairs (projective coordinates)."""
import hashlib, itertools


def point(v, p):
    return (1, 0) if v == p else (v, 1)


def nullspace(rows, p):
    """A non-zero solution of rows*m = 0 when the space is one-dimensional, else None."""
    rows = [r[:] for r in rows]
    pivots, rank = [], 0
    for c in range(4):
        piv = next((i for i in range(rank, len(rows)) if rows[i][c]), None)
        if piv is None:
            continue
        rows[rank], rows[piv] = rows[piv], rows[rank]
        inv = pow(rows[rank][c], -1, p)
        rows[rank] = [v * inv % p for v in rows[rank]]
        for i in range(len(rows)):
            if i != rank and rows[i][c]:
                f = rows[i][c]
                rows[i] = [(a - f * b) % p for a, b in zip(rows[i], rows[rank])]
        pivots.append(c)
        rank += 1
    if rank != 3:
        return None
    free = next(c for c in range(4) if c not in pivots)
    sol = [0] * 4
    sol[free] = 1
    for i, c in enumerate(pivots):
        sol[c] = -rows[i][free] % p
    return sol


def solve(page):
    d = page["evidence"][0]["json"]
    p = d["p"]
    equations = []
    for x, y in d["probes"]:
        (x1, x0), (y1, y0) = point(x, p), point(y, p)
        equations.append([y0 * x1 % p, y0 * x0 % p, -y1 * x1 % p, -y1 * x0 % p])
    for trio in itertools.combinations(equations, 3):
        m = nullspace(list(trio), p)
        if m and sum(sum(u * v for u, v in zip(m, e)) % p == 0 for e in equations) == len(equations) - 9:
            break
    a, b, c, e = m
    assert (a * e - b * c) % p
    out = []
    for y in d["target"]:
        y1, y0 = point(y, p)
        # inverse map: x = (e*y - b) / (a - c*y)
        num, den = (e * y1 - b * y0) % p, (a * y0 - c * y1) % p
        out.append(num * pow(den, -1, p) % p)
    text = bytes(out).decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"], text
    return text
