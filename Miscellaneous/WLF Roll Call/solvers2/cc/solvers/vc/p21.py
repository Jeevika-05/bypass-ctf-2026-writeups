"""Note 21: erasure decoding - interpolate each six-coefficient block from the surviving lanes."""
import collections, hashlib


def interpolate(points, p):
    n = len(points)
    rows = [[pow(x, i, p) for i in range(n)] + [y % p] for x, y in points]
    for c in range(n):
        piv = next(i for i in range(c, n) if rows[i][c])
        rows[c], rows[piv] = rows[piv], rows[c]
        inv = pow(rows[c][c], -1, p)
        rows[c] = [v * inv % p for v in rows[c]]
        for i in range(n):
            if i != c and rows[i][c]:
                f = rows[i][c]
                rows[i] = [(a - f * b) % p for a, b in zip(rows[i], rows[c])]
    return [row[n] for row in rows]


def solve(page):
    d = page["evidence"][0]["json"]
    p, xs = d["p"], dict(d["lane_calibration"])
    stripes = collections.defaultdict(list)
    for stripe, lane, value in d["packets"]:
        stripes[stripe].append((xs[lane], value))
    out = []
    for stripe in sorted(stripes):
        points = stripes[stripe]
        coefficients = interpolate(points[:6], p)
        assert all(sum(c * pow(x, i, p) for i, c in enumerate(coefficients)) % p == y for x, y in points)
        out += coefficients
    for data in (bytes(out), bytes(out).rstrip(b"\0")):
        if hashlib.sha256(data).hexdigest() == d["answer_sha256"]:
            return data.decode("ascii")
    raise ValueError("digest mismatch: %r" % bytes(out))
