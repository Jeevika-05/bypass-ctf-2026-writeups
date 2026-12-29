"""Composite-Ring Cipher: fit y = A*x + b mod 2^16 to 18 of 22 probes, then decrypt the target."""
import hashlib, random, struct


def solve(files):
    o = files["observations.json"]
    m, probes = o["modulus"], o["probes"]
    n = len(probes[0][0])

    def fit(sample):
        """M with [x, 1] * M = y, using odd (invertible) pivots only; None if singular mod 2"""
        rows = [list(x) + [1] + list(y) for x, y in sample]
        for c in range(n + 1):
            piv = next((i for i in range(c, n + 1) if rows[i][c] & 1), None)
            if piv is None:
                return None
            rows[c], rows[piv] = rows[piv], rows[c]
            inv = pow(rows[c][c], -1, m)
            rows[c] = [v * inv % m for v in rows[c]]
            for i in range(n + 1):
                if i != c and rows[i][c]:
                    rows[i] = [(a - rows[i][c] * b) % m for a, b in zip(rows[i], rows[c])]
        return [r[n + 1:] for r in rows]

    def apply(M, x):
        v = list(x) + [1]
        return [sum(v[i] * M[i][j] for i in range(n + 1)) % m for j in range(n)]

    rng = random.Random(1)
    for _ in range(20000):
        M = fit(rng.sample(probes, n + 1))
        if M is None:
            continue
        good = [(x, y) for x, y in probes if apply(M, x) == y]
        if len(good) >= len(probes) - 4:
            break
    else:
        raise ValueError("no consistent affine map")

    inverse = fit([(y, x) for x, y in rng.sample(good, n + 1)])
    while inverse is None or any(apply(inverse, y) != x for x, y in good):
        inverse = fit([(y, x) for x, y in rng.sample(good, n + 1)])

    for mapping in (inverse, M):
        raw = b"".join(struct.pack(">H", w) for block in o["target"] for w in apply(mapping, block))
        for cut in (raw, raw.rstrip(b"\x00"), raw[:-raw[-1]] if raw[-1] else raw):
            if hashlib.sha256(cut).hexdigest() == o["answer_sha256"]:
                return cut.decode("ascii")
    raise ValueError(f"answer hash mismatch: {raw!r}")
