"""Note 5: chained affine cipher over F31 with a permuted export bus and faulty calibration pairs."""
import collections, random, zlib


def rref(rows, ncols, p):
    rows = [r[:] for r in rows]
    rank = 0
    for c in range(ncols):
        piv = next((i for i in range(rank, len(rows)) if rows[i][c]), None)
        if piv is None:
            return None
        rows[rank], rows[piv] = rows[piv], rows[rank]
        inv = pow(rows[rank][c], -1, p)
        rows[rank] = [v * inv % p for v in rows[rank]]
        for i in range(len(rows)):
            if i != rank and rows[i][c]:
                f = rows[i][c]
                rows[i] = [(a - f * b) % p for a, b in zip(rows[i], rows[rank])]
        rank += 1
    return rows


def solve(page):
    ev = {e["name"]: e for e in page["evidence"]}
    cal, cap = ev["calibration.json"]["json"], ev["capture.json"]["json"]
    p, alpha = cal["modulus"], cap["alphabet"]
    # perm[j] = canonical channel shown on exported channel j (majority over label cards)
    votes = [collections.Counter() for _ in range(6)]
    for card in cal["channel_labels"]:
        for j, label in enumerate(card["exported"]):
            if label in card["canonical"]:
                votes[j][card["canonical"].index(label)] += 1
    perm = [v.most_common(1)[0][0] for v in votes]
    assert sorted(perm) == list(range(6))

    def canonical(out):
        c = [0] * 6
        for j, i in enumerate(perm):
            c[i] = out[j]
        return c

    samples = [(s["id"], s["stimulus"], canonical(s["exported"])) for s in cal["samples"]]
    rng = random.Random(1)
    while True:
        pick = rng.sample(samples, 7)
        solved = rref([x + [1] + y for _, x, y in pick], 7, p)
        if solved is None:
            continue
        matrix = [[solved[k][7 + i] for k in range(6)] for i in range(6)]
        shift = [solved[6][7 + i] for i in range(6)]
        bad = [sid for sid, x, y in samples
               if [(sum(a * v for a, v in zip(matrix[i], x)) + shift[i]) % p for i in range(6)] != y]
        if len(bad) == 9:
            break
    inverse = rref([matrix[i] + [int(i == j) for j in range(6)] for i in range(6)], 6, p)
    inverse = [row[6:] for row in inverse]
    prev, text = cap["initial_feedback"], ""
    for block in cap["blocks"]:
        out = canonical(block)
        mixed = [(o - s) % p for o, s in zip(out, shift)]
        state = [sum(a * v for a, v in zip(row, mixed)) % p for row in inverse]
        text += "".join(alpha[(s - f) % p] for s, f in zip(state, prev))
        prev = out
    assert zlib.crc32(text.encode()) == cap["crc32"], text
    return "%s|%s" % (text, ",".join(sorted(bad)))
