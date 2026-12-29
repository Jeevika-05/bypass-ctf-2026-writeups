"""Solvers for record 23 puzzle types."""
import collections
import hashlib
import itertools
import json

from s13 import solve_mod


def robust_poly(points, degree, errors, p):
    """Berlekamp-Welch: the degree-`degree` polynomial through all but `errors` points."""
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
    return coeffs


def evaluate(poly, x, p):
    return sum(c * pow(x, i, p) for i, c in enumerate(poly)) % p


def square_root(a, p):
    for r in range(p):
        if r * r % p == a:
            return r
    raise ValueError("not a square")


def field_of_mirrors(header, files):
    bench = json.loads(files["bench.json"])
    mirrors = json.loads(files["mirrors.json"])
    low, high = bench["prime_interval"]
    tests = bench["register_tests"]
    primes = [p for p in range(low, high + 1) if all(p % d for d in range(2, int(p ** .5) + 1))
              and sum((a * b + c - r) % p == 0 and 0 <= r < p for a, b, c, r in tests)
              == len(tests) - bench["register_faults"]]
    assert len(primes) == 1, primes
    p = primes[0]
    tags = bench["tag_calibration"]
    models = set()
    for (x1, t1), (x2, t2) in itertools.combinations(tags, 2):
        if (x1 - x2) % p == 0:
            continue
        gain = (t1 - t2) * pow(x1 - x2, -1, p) % p
        bias = (t1 - gain * x1) % p
        if gain and sum((gain * x + bias - t) % p == 0 for x, t in tags) == len(tags) - bench["tag_faults"]:
            models.add((gain, bias))
    assert len(models) == 1
    gain, bias = models.pop()
    rows = [((r["tag"] - bias) * pow(gain, -1, p) % p, r["pair"]) for r in mirrors["rows"]]
    degree, errors = mirrors["degree"], mirrors["corrupted_pairs"]
    total = robust_poly([(x, (u + v) % p) for x, (u, v) in rows], degree, errors, p)
    product = robust_poly([(x, u * v % p) for x, (u, v) in rows], 2 * degree, errors, p)
    # (f-g)^2 = sum^2 - 4*product
    disc = [(-4 * c) % p for c in product]
    for i, a in enumerate(total):
        for j, b in enumerate(total):
            disc[i + j] = (disc[i + j] + a * b) % p
    diff = [0] * (degree + 1)
    diff[degree] = square_root(disc[2 * degree], p)
    inverse = pow(2 * diff[degree], -1, p)
    for k in range(degree - 1, -1, -1):
        known = sum(diff[i] * diff[degree + k - i] for i in range(k + 1, degree) if 0 <= degree + k - i <= degree)
        diff[k] = (disc[degree + k] - known) * inverse % p
    half = pow(2, -1, p)
    f = [(s + d) * half % p for s, d in zip(total, diff)]
    g = [(s - d) * half % p for s, d in zip(total, diff)]
    bad = [x for x, (u, v) in rows if sorted((u, v)) != sorted((evaluate(f, x, p), evaluate(g, x, p)))]
    assert len(bad) == errors, len(bad)
    low_vec, high_vec = sorted((f, g))
    return "%d,%d,%d|%s|%s|%s" % (p, gain, bias, ",".join(map(str, low_vec)), ",".join(map(str, high_vec)),
                                  ",".join(map(str, sorted(bad))))


def lane_permutation(header, files):
    d = json.loads(files["card.json"])
    width = d["width"]
    pairs = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in d["calibration"]]
    mapping = []  # emitted column j = original column src XOR mask
    for j in range(width):
        votes = collections.Counter((src, orig[src] ^ out[j]) for orig, out in pairs for src in range(width))
        (src, mask), count = votes.most_common(1)[0]
        assert count >= len(pairs) - d["faults"]
        mapping.append((src, mask))
    lanes = [files["lanes/%d.bin" % j] for j in range(width)]
    data = bytearray(len(lanes[0]) * width)
    for j, (src, mask) in enumerate(mapping):
        data[src::width] = bytes(v ^ mask for v in lanes[j])
    data = bytes(data[: d["size"]])
    assert hashlib.sha256(data).hexdigest() == d["archive_sha256"]
    return data[256:304].decode("ascii")


SOLVERS = {"Field of Mirrors": field_of_mirrors, "Lane Permutation": lane_permutation}
