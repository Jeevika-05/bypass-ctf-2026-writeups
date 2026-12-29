import itertools, sys
from common import *
import gf2
sys.path.insert(0, ROOT)
from solve import nullspace

f = load(14)

c = f["Triangular Function"]
o = obs(c, "observations.json")
w, probes = o["width"], o["probes"]
terms = []
for i in range(w):
    fits = []
    for pair in itertools.combinations(range(i), 2) if i >= 2 else [None]:
        eqs = []
        for x, y in probes:
            r = (y >> i ^ x >> i) & 1
            if pair:
                r ^= x >> pair[0] & x >> pair[1] & 1
            eqs.append(((x & ((1 << i) - 1)) | 1 << i, r))
        v = gf2.solve(eqs, i + 1)
        if v is not None:
            fits.append((v, pair))
    assert len(fits) == 1, (i, len(fits))
    terms.append(fits[0])
out = b""
for y in o["target"]:
    x = 0
    for i, (v, pair) in enumerate(terms):
        bit = (y >> i & 1) ^ (bin(x & v & ((1 << i) - 1)).count("1") & 1) ^ (v >> i & 1)
        if pair:
            bit ^= x >> pair[0] & x >> pair[1] & 1
        x |= bit << i
    out += x.to_bytes(w // 8, "big")
    last = x
print(out)
little = b"".join(int.from_bytes(out[k:k + 3], "big").to_bytes(3, "little") for k in range(0, len(out), 3))
print(little)
check(c, little.rstrip(b"\0").decode()) or check(c, out.rstrip(b"\0").decode())

c = f["Projective Alphabet"]
o = obs(c, "observations.json")
p, probes, target = o["p"], o["probes"], o["target"]
hom = lambda x: (1, 0) if x == p else (x, 1)


def row(x, y):
    (x1, x2), (y1, y2) = hom(x), hom(y)
    return [x1 * y2 % p, x2 * y2 % p, -x1 * y1 % p, -x2 * y1 % p]


for tri in itertools.combinations(probes, 3):
    ns = nullspace([row(*t) for t in tri], 4, p)
    if len(ns) == 1:
        m = ns[0]
        a, b, cc, d = m
        if (a * d - b * cc) % p and sum(sum(u * v for u, v in zip(row(*r), m)) % p != 0 for r in probes) <= 9:
            break
msg = []
for t in target:                                      # invert the map
    y1, y2 = hom(t)
    u, v = (d * y1 - b * y2) % p, (-cc * y1 + a * y2) % p
    msg.append(u * pow(v, -1, p) % p if v else p)
print(msg)
check(c, bytes(msg).rstrip(b"\0").decode())
