"""Note 1: two degree-7 polynomials, unordered residue pairs, 9 bad pairs, mod 65537.

f+g and f*g do not depend on the order of a pair. f+g is a Reed-Solomon word (degree 7),
which exposes the bad rows; f*g (degree 14) is interpolated from the good rows; f-g is the
square root of (f+g)^2 - 4fg.
"""


def solve_mod(a, b, p):
    m = [row + [v] for row, v in zip(a, b)]
    cols, pivots, r = len(a[0]), [], 0
    for c in range(cols):
        piv = next((i for i in range(r, len(m)) if m[i][c] % p), None)
        if piv is None:
            continue
        m[r], m[piv] = m[piv], m[r]
        inv = pow(m[r][c], -1, p)
        m[r] = [v * inv % p for v in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c]:
                f = m[i][c]
                m[i] = [(u - f * v) % p for u, v in zip(m[i], m[r])]
        pivots.append(c)
        r += 1
    assert all(row[-1] == 0 for row in m[r:]), "inconsistent"
    x = [0] * cols
    for i, c in enumerate(pivots):
        x[c] = m[i][-1]
    return x


def ev(f, x, p):
    r = 0
    for c in reversed(f):
        r = (r * x + c) % p
    return r


def sqrt_mod(a, p):
    return next(r for r in range(p) if r * r % p == a)


def solve(page):
    d = page["evidence"][0]["json"]
    p, deg, e = d["modulus"], d["degree_each"], d["bad_pairs"]
    rows = [(r["x"], r["unordered_pair"]) for r in d["rows"] if r["unordered_pair"]]
    k = deg + 1
    # Berlekamp-Welch on the sum
    a, b = [], []
    for x, (u, v) in rows:
        y = (u + v) % p
        a.append([pow(x, i, p) for i in range(k + e)] + [-y * pow(x, i, p) % p for i in range(e)])
        b.append(y * pow(x, e, p) % p)
    sol = solve_mod(a, b, p)
    q, err = sol[:k + e], sol[k + e:] + [1]
    s = [0] * k
    for i in range(k - 1, -1, -1):
        s[i] = q[i + e]
        for j in range(e + 1):
            q[i + j] = (q[i + j] - s[i] * err[j]) % p
    assert not any(q)
    good = [(x, uv) for x, uv in rows if ev(s, x, p) == sum(uv) % p]
    bad = sorted(x for x, uv in rows if ev(s, x, p) != sum(uv) % p)
    assert len(bad) == e
    # product, degree 2*deg
    prod = solve_mod([[pow(x, i, p) for i in range(2 * deg + 1)] for x, _ in good],
                     [u * v % p for _, (u, v) in good], p)
    disc = [0] * (2 * deg + 1)
    for i in range(k):
        for j in range(k):
            disc[i + j] = (disc[i + j] + s[i] * s[j]) % p
    disc = [(c - 4 * pr) % p for c, pr in zip(disc, prod)]
    # polynomial square root, from the top coefficient down
    h = [0] * k
    h[deg] = sqrt_mod(disc[2 * deg], p)
    inv = pow(2 * h[deg], -1, p)
    for i in range(deg - 1, -1, -1):
        t = deg + i
        cross = sum(h[m] * h[t - m] for m in range(i + 1, deg) if i < t - m < k) % p
        h[i] = (disc[t] - cross) * inv % p
    check = [0] * (2 * deg + 1)
    for i in range(k):
        for j in range(k):
            check[i + j] = (check[i + j] + h[i] * h[j]) % p
    assert check == disc
    half = pow(2, -1, p)
    f = [(x + y) * half % p for x, y in zip(s, h)]
    g = [(x - y) * half % p for x, y in zip(s, h)]
    lo, hi = sorted([f, g])
    return "|".join(",".join(map(str, v)) for v in (lo, hi, bad))
