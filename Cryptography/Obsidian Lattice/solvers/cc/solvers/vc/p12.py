"""Note 12: per-channel exponents found by discrete log (group order 65536), then inverted."""
import hashlib


def solve(page):
    d = page["evidence"][0]["json"]
    p = d["p"]
    exponents = []
    for base, image in d["calibration"]:
        value, e = 1, 0
        while value != image:
            value, e = value * base % p, e + 1
        exponents.append(e)
    inverse = [pow(e, -1, p - 1) for e in exponents]
    text = bytes(pow(c, inverse[j % len(inverse)], p) for j, c in enumerate(d["target"])).decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"], text
    return text
