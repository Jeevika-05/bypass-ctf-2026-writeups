"""Solvers for record 30 puzzle types."""
import hashlib
import json
import random

from s13 import solve_mod


def solve_square(rows, p):
    """solve_mod for a system that must be consistent; None if it is not."""
    try:
        return solve_mod(rows, p)
    except AssertionError:
        return None


def composite_register(header, files):
    d = json.loads(files["observations.json"])
    p, probes = d["p"], d["probes"]
    n = len(probes[0][0])
    rng = random.Random(1)
    model = []
    for j in range(n):
        rows = [a + [1, b[j]] for a, b in probes]
        for _ in range(5000):
            sol = solve_square(rng.sample(rows, n + 2), p)
            if sol and sum((sum(c * v for c, v in zip(sol, r[:-1])) - r[-1]) % p == 0 for r in rows) >= len(rows) - 5:
                break
        else:
            raise ValueError("cell %d" % j)
        model.append(sol)
    out = []
    for block in d["target"]:
        out += solve_mod([model[j][:n] + [(block[j] - model[j][n]) % p] for j in range(n)], p)
    text = bytes(out).rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"]
    return text


def circular_multiplication(header, files):
    d = json.loads(files["observations.json"])
    p = d["p"]
    n = len(d["probes"][0][0])
    rows = [[x[(k - i) % n] for i in range(n)] + [y[k]] for x, y in d["probes"] for k in range(n)]
    kernel = solve_mod(rows, p)
    out = []
    for block in d["target"]:
        out += solve_mod([[kernel[(k - i) % n] for i in range(n)] + [block[k]] for k in range(n)], p)
    text = bytes(out).rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"]
    return text


SOLVERS = {"Composite Register": composite_register, "Circular Multiplication": circular_multiplication}
