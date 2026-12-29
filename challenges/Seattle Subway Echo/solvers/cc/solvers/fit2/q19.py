"""Batch 19: degree-2 Boolean permutation (per-bit ANF RANSAC over GF(2)) and bit-permute + XOR-mask bus."""
import hashlib, itertools, random, zlib

par = lambda v: bin(v).count("1") & 1


def solve_gf2(rows, rhs, n):
    piv = {}
    for r, v in zip(rows, rhs):
        r |= v << n
        for c in sorted(piv, reverse=True):
            if r >> c & 1:
                r ^= piv[c]
        low = r & ((1 << n) - 1)
        if low == 0:
            if r >> n & 1:
                return None
            continue
        c = low.bit_length() - 1
        for k in list(piv):
            if piv[k] >> c & 1:
                piv[k] ^= r
        piv[c] = r
    if len(piv) < n:
        return None
    return sum(1 << c for c, r in piv.items() if r >> n & 1)


def nonlinear(case):
    j = case["observations"][0]["json"]
    ex = j["examples"]
    monos = [()] + [(i,) for i in range(8)] + list(itertools.combinations(range(8), 2))
    feat = lambda x: sum(1 << k for k, m in enumerate(monos) if all(x >> b & 1 for b in m))
    F = [feat(x) for x, _ in ex]
    rng = random.Random(19)
    anf = []
    total = 0
    for bit in range(8):
        ys = [y >> bit & 1 for _, y in ex]
        best = None
        for _ in range(1500):
            idx = rng.sample(range(len(ex)), len(monos))
            s = solve_gf2([F[i] for i in idx], [ys[i] for i in idx], len(monos))
            if s is None:
                continue
            bad = sum(par(F[i] & s) != ys[i] for i in range(len(ex)))
            if best is None or bad < best[0]:
                best = (bad, s)
        total += best[0]
        anf.append(best[1])
    print("  wrong output bits among samples:", total)
    table = [sum(par(feat(x) & anf[b]) << b for b in range(8)) for x in range(256)]
    assert sorted(table) == list(range(256)), "not a permutation"
    inv = {y: x for x, y in enumerate(table)}
    pt = bytes(inv[c] for c in j["ciphertext"])
    assert zlib.crc32(pt) == j["crc32"], pt
    return "%s|%s" % (pt.decode("ascii"), bytes(table).hex())


def bus(case):
    j = case["observations"][0]["json"]
    pr = j["probes"]
    perm, mask = [], []
    for i in range(32):
        best = None
        for s in range(32):
            ones = sum(((y >> i) ^ (x >> s)) & 1 for x, y in pr)
            miss = min(ones, len(pr) - ones)
            if best is None or miss < best[0]:
                best = (miss, s, int(ones * 2 > len(pr)))
        assert best[0] <= 9, best
        perm.append(best[1]); mask.append(best[2])
    assert sorted(perm) == list(range(32))
    words = []
    for y in j["target"]:
        x = 0
        for i in range(32):
            x |= ((y >> i & 1) ^ mask[i]) << perm[i]
        words.append(x)
    msg = b"".join(w.to_bytes(4, "little") for w in words).rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(msg.encode()).hexdigest() == j["answer_sha256"], msg
    return msg


SOLVERS = [nonlinear, bus]
