"""Note 18: recover a byte-wide bit permutation + XOR mask, then Hamming(7,4) decode."""
import hashlib


def solve(page):
    d = page["evidence"][0]["json"]
    probes = d["probes"]  # [logical, physical]
    source = []
    for j in range(8):
        errors, i, mask = min((sum((x >> i ^ m) & 1 != y >> j & 1 for x, y in probes), i, m)
                              for i in range(8) for m in (0, 1))
        assert errors <= 11
        source.append((i, mask))
    assert sorted(i for i, _ in source) == list(range(8))
    nibbles = []
    for y in d["channel"]:
        x = sum(((y >> j ^ mask) & 1) << i for j, (i, mask) in enumerate(source))
        w = [x >> k & 1 for k in range(7)]
        syndrome = 0
        for pos in range(1, 8):
            if w[pos - 1]:
                syndrome ^= pos
        if syndrome:
            w[syndrome - 1] ^= 1
        nibbles.append(w[2] << 3 | w[4] << 2 | w[5] << 1 | w[6])
    text = bytes(nibbles[k] << 4 | nibbles[k + 1] for k in range(0, len(nibbles), 2)).decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"], text
    return text
