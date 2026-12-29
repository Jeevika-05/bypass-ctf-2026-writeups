import itertools, zlib
from common import *

c = load(1)["Sheared Codebook"]
cap, train = obs(c, "capture.json"), obs(c, "codebook-calibration.json")["training"]


def encode(n):
    d = [(n >> (3 - i)) & 1 for i in range(4)]      # positions 3,5,6,7
    b = [0, 0, d[0], 0, d[1], d[2], d[3]]
    for p in (1, 2, 4):
        b[p - 1] = sum(b[i - 1] for i in range(1, 8) if i & p and i != p) % 2
    return b


# observed[i] = codeword[perm[i]] ^ pol[i]
agree = [[sum(o[i] ^ encode(n)[j] for n, o in train) for j in range(7)] for i in range(7)]
best = max((sum(max(agree[i][j], len(train) - agree[i][j]) for i, j in enumerate(p)), p)
           for p in itertools.permutations(range(7)))
perm = best[1]
pol = [int(agree[i][j] > len(train) / 2) for i, j in enumerate(perm)]
print("perm", perm, "pol", pol, "bit errors", 7 * len(train) - best[0])

W = cap["word_count"]
planes = [[int(b) for b in cap["bits"][k * W:(k + 1) * W]] for k in range(7)]
for order in itertools.permutations(range(7)):      # order[i] = block holding exported bit i
    nibbles = []
    for w in range(W):
        word = [0] * 7
        for i in range(7):
            word[perm[i]] = planes[order[i]][w] ^ pol[i]
        s = 0
        for pos in range(1, 8):
            if word[pos - 1]:
                s ^= pos
        if s:
            word[s - 1] ^= 1
        nibbles.append(word[2] * 8 + word[4] * 4 + word[5] * 2 + word[6])
    raw = bytes(a * 16 + b for a, b in zip(nibbles[::2], nibbles[1::2]))
    if zlib.crc32(raw[:-4]).to_bytes(4, "big") == raw[-4:]:
        print("plane order", [cap["planes"][k] for k in order], order)
        msg = raw[:-4].decode()
        check(c, "%s|%s|%s" % (msg, ",".join(map(str, perm)), "".join(map(str, pol))))
