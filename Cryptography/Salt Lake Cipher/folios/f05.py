import sys
from common import *
sys.path.insert(0, ROOT)
from solve import berlekamp_welch, peval

f = load(5)

c = f["Split Codeword"]
o = obs(c, "observations.json")
p, data = o["p"], o["observations"]
# monic degree 9: subtract x^9 and decode the rest
low = berlekamp_welch([(x, (y - pow(x, 9, p)) % p) for x, y in data], 8, 5, p)
F = low + [1]
print("bad", sum(peval(F, x, p) != y for x, y in data))
roots = [x for x in range(p) if peval(F, x, p) == 0]
assert len(roots) == 9
check(c, ",".join(map(str, roots)))

c = f["Adjacent Powers"]
o = obs(c, "observations.json")
perm = {a: b for _, a, b in o["probes"]}
inv = {b: a for a, b in perm.items()}
target = next(v for k, v in o.items() if k.startswith("target"))
check(c, ",".join(str(inv[t]) for t in target))
