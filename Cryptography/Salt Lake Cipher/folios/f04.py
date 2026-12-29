import random
from common import *
import gf2

f = load(4)
par = lambda v: bin(v).count("1") & 1

# ---- Binary Lattice: consensus per output bit ----
c = f["Binary Lattice"]
o = obs(c, "binary-calibration.json")
w, traces, limit = o["width"], o["traces"], o["max_faults_per_output_bit"]
rng = random.Random(0)
masks = []
for k in range(w):
    data = [(x | 1 << w, y >> k & 1) for x, y in traces]
    for _ in range(100000):
        v = gf2.solve(rng.sample(data, w + 4), w + 1)
        if v is not None and sum(par(m & v) != r for m, r in data) <= limit:
            masks.append(v)
            break
    else:
        raise SystemExit("bit %d failed" % k)
out = []
for y in o["capture"]:
    x = gf2.solve([(m & ((1 << w) - 1), (y >> k & 1) ^ (m >> w)) for k, m in enumerate(masks)], w)
    out.append("%05x" % x)
check(c, ",".join(out))

# ---- Mixed Radix ----
c = f["Mixed Radix"]
o = obs(c, "observations.json")
bases = o["bases"]


def digits(v):
    d = []
    for b in bases:
        d.append(v % b)
        v //= b
    return d


D = [(digits(v), e) for v, e in o["probes"]]
n = len(bases)
perm = []                                            # exported[i] = digit[perm[i]]
for i in range(n):
    cand = [j for j in range(n) if all(d[j] == e[i] for d, e in D)]
    assert len(cand) == 1, cand
    perm.append(cand[0])
d = [0] * n
for i, j in enumerate(perm):
    d[j] = o["target"][i]
v, m = 0, 1
for x, b in zip(d, bases):
    v, m = v + x * m, m * b
check(c, str(v))
