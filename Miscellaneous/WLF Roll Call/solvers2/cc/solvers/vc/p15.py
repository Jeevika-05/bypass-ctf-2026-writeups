"""Note 15: roots of a split degree-9 polynomial over F1000003 (exhaustive evaluation)."""
import hashlib


def solve(page):
    d = page["evidence"][0]["json"]
    p, coefficients = d["p"], d["coefficients"]  # constant term first, monic
    high_first = coefficients[::-1]
    roots = []
    for x in range(p):
        r = 0
        for c in high_first:
            r = (r * x + c) % p
        if not r:
            roots.append(x)
    assert len(roots) == 9, roots
    text = ",".join(map(str, roots))
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"]
    return text
