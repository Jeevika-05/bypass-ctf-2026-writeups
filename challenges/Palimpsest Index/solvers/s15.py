"""Solvers for record 15 puzzle types."""
import hashlib
import itertools
import json


def overlapping_export(header, files):
    d = json.loads(files["observations.json"])
    ring = {}
    for start, rotation, fragment in d["records"]:
        n = len(fragment)
        original = [fragment[(i - rotation) % n] for i in range(n)]
        for i, v in enumerate(original):
            assert ring.setdefault((start + i) % 101, v) == v
    return ",".join(str(ring[i]) for i in d["indices"])


def residue_mirror(header, files):
    d = json.loads(files["observations.json"])
    combined = {0}
    modulus = 1
    for p, s, q, a, b, quad, cubic in d["rows"]:
        roots = [v for v in range(p) if (v * v - s * v + q) % p == 0
                 and (a * v * v + b * v) % p == quad and (v ** 3 + 3 * v + 5) % p == cubic]
        assert roots, p
        inv = pow(modulus, -1, p)
        combined = {x + modulus * ((r - x) * inv % p) for x in combined for r in roots}
        modulus *= p
    found = [str(x) for x in combined if x < 2 ** 105
             and hashlib.sha256(str(x).encode()).hexdigest() == d["answer_sha256"]]
    assert len(found) == 1
    return found[0]


SOLVERS = {"Overlapping Export": overlapping_export, "Residue Mirror": residue_mirror}
