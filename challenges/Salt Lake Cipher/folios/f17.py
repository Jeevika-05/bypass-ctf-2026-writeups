import zlib
from common import *

f = load(17)

c = f["Carry Cipher"]
o = obs(c, "observations.json")
p, probes = o["p"], o["probes"]
found = []
for a in range(1, p):
    for b in range(1, p):
        starts = set()
        for x, y in probes:
            S = (y[0] - a * x[0] - b) % p
            starts.add(S)
            for xi, yi in zip(x, y):
                if (a * xi + b + S - yi) % p:
                    break
                S = (3 * S + 5 * xi + yi) % p
            else:
                continue
            break
        else:
            if len(starts) == 1:
                found.append((a, b, starts.pop()))
assert len(found) == 1, found
a, b, S = found[0]
msg = []
for y in o["target"]:
    x = (y - b - S) * pow(a, -1, p) % p
    msg.append(x)
    S = (3 * S + 5 * x + y) % p
print(msg)
check(c, bytes(msg).rstrip(b"\0").decode())

c = f["Trellis Echo"]
cap, known = obs(c, "capture.json"), obs(c, "known-experiments.json")
par = lambda v: bin(v).count("1") & 1
nch = known["output_channels"]
samples = []                                          # (x, output bits)
for ex in known["training"]:
    h = 0
    for i, bit in enumerate(ex["input"]):
        x = (h << 1) | int(bit)
        samples.append((x, ex["output"][i * nch:(i + 1) * nch]))
        h = x & 15
masks, pol = [], []
for k in range(nch):
    score, m, q = max((sum((par(x & m) ^ q) == int(out[k]) for x, out in samples), m, q)
                      for m in range(1, 32) for q in (0, 1))
    print("channel", k, "mask", m, "pol", q, "errors", len(samples) - score)
    masks.append(m)
    pol.append(q)
enc = cap["encoded"]
paths = {0: (0, "")}
for i in range(len(enc) // nch):
    got, nxt = enc[i * nch:(i + 1) * nch], {}
    for h, (cost, bits) in paths.items():
        for bit in (0, 1):
            x = (h << 1) | bit
            d = sum((par(x & m) ^ q) != int(g) for m, q, g in zip(masks, pol, got))
            cand = (cost + d, bits + str(bit))
            if x & 15 not in nxt or cand[0] < nxt[x & 15][0]:
                nxt[x & 15] = cand
    paths = nxt
cost, bits = paths[0]
data = bits[:-4]
raw = bytes(int(data[i:i + 8], 2) for i in range(0, len(data), 8))
print("path errors", cost, "crc", zlib.crc32(raw[:-4]).to_bytes(4, "big") == raw[-4:])
check(c, "%s|%s|%s" % (raw[:-4].decode(), ",".join(map(str, masks)), "".join(map(str, pol))))
