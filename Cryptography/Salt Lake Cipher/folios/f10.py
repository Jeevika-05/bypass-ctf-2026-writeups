import itertools, random, sys, zlib
from fractions import Fraction
from common import *
sys.path.insert(0, ROOT)
from solve import solve_linear

f = load(10)

c = f["Sparse Quadratic Instrument"]
o = obs(c, "observations.json")
p, probes = o["p"], o["probes"]
pairs = list(itertools.combinations(range(7), 2))
data = [([1] + x + [x[i] * x[j] % p for i, j in pairs], y) for x, y in probes]
print("probes", len(data))
rng = random.Random(0)
for trial in range(500000):
    sub = rng.sample(data, 30)
    v = solve_linear([r for r, _ in sub], [t for _, t in sub], p)
    if v and sum(sum(a * b for a, b in zip(r, v)) % p == t for r, t in data) >= len(data) - 18:
        break
print("trials", trial, "nonzero cross", sum(1 for a in v[8:] if a))
check(c, ",".join(map(str, v)))

c = f["Fractional Press"]
o = obs(c, "press.json")
alpha, w = o["alphabet"], o["weights"]
tot = sum(w)
tag = Fraction(int(o["tag_hex"], 16), 2 ** o["denominator_power"])
msg = ""
for _ in range(o["length"]):
    s = tag * tot
    acc = 0
    for ch, wt in zip(alpha, w):
        if acc <= s < acc + wt:
            msg += ch
            tag = (s - acc) / wt
            break
        acc += wt
crc = next(v for k, v in o.items() if k.startswith("crc"))
print("crc", zlib.crc32(msg.encode()) == crc)
check(c, msg)
