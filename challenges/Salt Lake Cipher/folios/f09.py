import itertools, sys
from common import *
sys.path.insert(0, ROOT)
from solve import crt, solve_linear

f = load(9)

c = f["Residue Mirror"]
moduli, res = [], []
for p, s, q, a, b, t2, t3 in obs(c, "observations.json")["rows"]:
    v = [x for x in range(p) if (x * x - s * x + q) % p == 0
         and (a * x * x + b * x) % p == t2 and (x ** 3 + 3 * x + 5) % p == t3]
    if len(v) == 1:
        moduli.append(p)
        res.append(v[0])
    else:
        print("row", p, "candidates", v)
N = crt(res, moduli)
assert N < 2 ** 105
check(c, str(N))

c = f["Serial Operators"]
o = obs(c, "observations.json")
p = o["p"]
maps = {}
for k in sorted({r[0] for r in o["probes"]}):
    data = [(x, y) for l, x, y in o["probes"] if l == k]
    for (x1, y1), (x2, y2) in itertools.combinations(data, 2):
        a = (y1 - y2) * pow(x1 - x2, -1, p) % p
        b = (y1 - a * x1) % p
        n = sum((a * x + b - y) % p == 0 for x, y in data)
        if n > max(2, len(data) // 2):
            break
    print(k, n, "/", len(data))
    maps[k] = (a, b)
v = o["terminal"]
for k in reversed(o["program"]):
    a, b = maps[k]
    v = (v - b) * pow(a, -1, p) % p
check(c, str(v))
