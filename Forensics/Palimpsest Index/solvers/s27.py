"""Solvers for record 27 puzzle types."""
import itertools
import json
import random


def nonlinear_parity(header, files):
    d = json.loads(files["logic-samples.json"])
    width, examples = d["width"], d["examples"]
    monomials = [0] + [1 << i for i in range(width)] + [1 << i | 1 << j for i, j in itertools.combinations(range(width), 2)]
    features = lambda x: sum(1 << k for k, m in enumerate(monomials) if x & m == m)
    rows = [(features(x), y) for x, y in examples]
    rng = random.Random(1)

    def solve(sample):
        pivots = {}
        for mask, value in sample:
            for bit, (m, v) in pivots.items():
                if mask >> bit & 1:
                    mask, value = mask ^ m, value ^ v
            if not mask:
                if value:
                    return None
                continue
            bit = mask.bit_length() - 1
            pivots = {b: (m ^ mask, v ^ value) if m >> bit & 1 else (m, v) for b, (m, v) in pivots.items()}
            pivots[bit] = (mask, value)
        if len(pivots) < len(monomials):
            return None
        return sum(1 << b for b, (_, v) in pivots.items() if v)

    functions = []
    for out in range(width):
        data = [(m, y >> out & 1) for m, y in rows]
        best = (0, None)
        for _ in range(6000):
            coeffs = solve(rng.sample(data, len(monomials) + 6))
            if coeffs is None:
                continue
            good = sum(bin(m & coeffs).count("1") & 1 == v for m, v in data)
            if good > best[0]:
                best = (good, coeffs)
            if good > 0.9 * len(data):
                break
        functions.append(best[1])
    table = [sum((bin(features(x) & f).count("1") & 1) << i for i, f in enumerate(functions)) for x in range(1 << width)]
    assert sorted(table) == list(range(1 << width))
    inverse = {y: x for x, y in enumerate(table)}
    message = d["ciphertext"]
    message = bytes.fromhex(message) if isinstance(message, str) else message
    plain = bytes(inverse[y] for y in message).decode("ascii")
    return plain + "|" + bytes(table).hex()


def congruence_matrix(header, files):
    from s13 import solve_mod
    d = json.loads(files["observations.json"])
    tables = d["tables"]
    value = [0] * 5
    modulus = 1
    for t in tables:
        p, rows = t["p"], t["rows"]
        found = set()
        rng = random.Random(1)
        for _ in range(4000):
            try:
                sol = solve_mod(rng.sample(rows, 5), p)
            except AssertionError:
                continue
            if sum((sum(c * s for c, s in zip(r, sol)) - r[5]) % p == 0 for r in rows) == len(rows) - 3:
                found.add(tuple(sol))
        assert len(found) == 1, (p, len(found))
        sol = found.pop()
        inv = pow(modulus, -1, p)
        value = [v + modulus * ((s - v) * inv % p) for v, s in zip(value, sol)]
        modulus *= p
    return ",".join(map(str, value))


SOLVERS = {"Nonlinear Parity": nonlinear_parity, "Congruence Matrix": congruence_matrix}
