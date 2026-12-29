"""Note 13: pick the true root of each quadratic using the two tags, then CRT."""
import hashlib


def solve(page):
    d = page["evidence"][0]["json"]
    value, modulus = 0, 1
    for p, s, prod, a, b, quad, cubic in d["rows"]:
        hits = [v for v in range(p) if (v * v - s * v + prod) % p == 0
                and (a * v * v + b * v) % p == quad and (v ** 3 + 3 * v + 5) % p == cubic]
        assert len(hits) == 1, (p, hits)
        step = (hits[0] - value) * pow(modulus, -1, p) % p
        value += modulus * step
        modulus *= p
    text = str(value)
    assert value < 2 ** 105 and hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"]
    return text
