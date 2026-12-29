import sys
from common import *
sys.path.insert(0, ROOT)
from solve import berlekamp_welch, peval, dlog

f = load(13)

c = f["Numbered Shares"]
o = obs(c, "observations.json")
p = o["p"]
where = {((x * x + 17 * x + 9) % p, (x ** 3 + 3 * x) % p): x for x in range(1, 101)}
pts = [(where[a, b], y) for a, b, y in o["shares"]]
F = berlekamp_welch(pts, 11, 9, p)
print("bad", sum(peval(F, x, p) != y for x, y in pts), "of", len(pts))
check(c, ",".join(map(str, F)))

c = f["Exponent Ledger"]
o = obs(c, "observations.json")
p = o["p"]
ex = [dlog(g, v, p, p - 1) for g, v in o["calibration"]]
assert all(e % 2 for e in ex)
dec = [pow(e, -1, p - 1) for e in ex]
check(c, "".join(chr(pow(t, dec[j % 8], p)) for j, t in enumerate(o["target"])))
