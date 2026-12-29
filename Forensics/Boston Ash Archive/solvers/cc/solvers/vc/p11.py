"""Note 11: affine map over F257 from probes with single bad cells; consensus per output cell."""
import hashlib, random


def rref(rows, ncols, p):
    rows = [r[:] for r in rows]
    for c in range(ncols):
        piv = next((i for i in range(c, len(rows)) if rows[i][c]), None)
        if piv is None:
            return None
        rows[c], rows[piv] = rows[piv], rows[c]
        inv = pow(rows[c][c], -1, p)
        rows[c] = [v * inv % p for v in rows[c]]
        for i in range(len(rows)):
            if i != c and rows[i][c]:
                f = rows[i][c]
                rows[i] = [(a - f * b) % p for a, b in zip(rows[i], rows[c])]
    return rows


def solve(page):
    d = page["evidence"][0]["json"]
    p, probes = d["p"], d["probes"]
    n = len(probes[0][0])
    rng = random.Random(1)
    models = []
    for cell in range(n):
        rows = [x + [1, y[cell]] for x, y in probes]
        best = (-1, None)
        for _ in range(3000):
            solved = rref(rng.sample(rows, n + 1), n + 1, p)
            if solved is None:
                continue
            model = [solved[i][n + 1] for i in range(n + 1)]
            hits = sum((sum(a * b for a, b in zip(model, r[:-1])) - r[-1]) % p == 0 for r in rows)
            if hits > best[0]:
                best = (hits, model)
            if best[0] >= len(rows) - 5:
                break
        models.append(best[1])
    inverse = rref([m[:n] + [int(i == j) for j in range(n)] for i, m in enumerate(models)], n, p)
    data = []
    for block in d["target"]:
        mixed = [(y - m[n]) % p for y, m in zip(block, models)]
        data += [sum(a * b for a, b in zip(row[n:], mixed)) % p for row in inverse]
    text = bytes(data).rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"], text
    return text
