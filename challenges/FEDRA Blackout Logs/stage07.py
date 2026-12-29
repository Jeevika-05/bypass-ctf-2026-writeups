# Stage 7: bit-plane permutation and masked parity rows
import hashlib, json, struct
from collections import Counter

card = json.load(open("stage07/r0/card.json"))
wiring = []
for k in range(8):
    n, src, pol = max((sum(((o >> s & 1) ^ p) == (e >> k & 1) for o, e in card["samples"]), s, p)
                      for s in range(8) for p in (0, 1))
    wiring.append((src, pol))
assert sorted(s for s, _ in wiring) == list(range(8))
planes = []
for k in range(8):
    raw = open(f"stage07/r0/{k}.rle", "rb").read()
    bits = []
    for bit, count in struct.iter_unpack("<BI", raw):
        bits += [bit] * count
    planes.append(bits)
data = bytearray(card["size"])
for i in range(card["size"]):
    for k, (src, pol) in enumerate(wiring):
        data[i] |= (planes[k][i] ^ pol) << src
assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
ans0 = data[256:304].decode()

j = json.load(open("stage07/r1/observations.json"))
wiring = []
for k in range(7):
    votes = Counter()
    for s in range(7):
        for orig, out in j["probes"]:
            votes[s, orig[s] ^ out[k]] += 1
    wiring.append(votes.most_common(1)[0][0])
assert sorted(s for s, _ in wiring) == list(range(7))
text = bytearray()
for row in j["target"]:
    orig = [None] * 7
    for (src, mask), v in zip(wiring, row):
        if v is not None:
            orig[src] = v ^ mask
    hole = orig.index(None)
    x = 0
    for v in orig:
        x ^= v or 0
    orig[hole] = x
    text += bytes(orig[:6])
ans1 = text.decode()
assert hashlib.sha256(text).hexdigest() == j["answer_sha256"]

print(ans0, ans1, sep="\n")
open("prev_s8.txt", "w", newline="").write(ans0 + "\n" + ans1)
