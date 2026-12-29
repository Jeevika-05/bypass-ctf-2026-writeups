import itertools, random
from common import *

f = load(2)

# ---- Residue Chronicle ----
c = f["Residue Chronicle"]
cap = {r["channel"]: r["captured"] for r in obs(c, "captures.json")["records"]}
cal = obs(c, "channel-calibration.json")
res = []
for ch in obs(c, "channel-calibration.json")["channels"]:
    p, v = ch["modulus"], ch["test_vectors"]
    for (x1, y1), (x2, y2) in itertools.combinations(v, 2):
        if (x1 - x2) % p:
            g = (y1 - y2) * pow(x1 - x2, -1, p) % p
            b = (y1 - g * x1) % p
            if g and sum((g * x + b - y) % p == 0 for x, y in v) >= len(v) - 2:
                break
    res.append((ch["channel"], p, (cap[ch["channel"]] - b) * pow(g, -1, p) % p))
info = obs(c, "captures.json")
want = info["sha256"]
for bad in itertools.combinations(range(len(res)), info["faults"]):
    x, m = 0, 1
    for i, (_, p, r) in enumerate(res):
        if i not in bad:
            x += m * ((r - x) * pow(m, -1, p) % p)
            m *= p
            if m >> 150 and x >> 150:
                break
    else:
        if x >> 150 == 0 and hashlib.sha256(x.to_bytes(19, "big")).hexdigest() == want:
            check(c, "%d|%s" % (x, ",".join(sorted(res[i][0] for i in bad))))
            break

# ---- Two Half-Rounds ----
c = f["Two Half-Rounds"]
o = obs(c, "observations.json")
F, G = {}, {}
for a, b in o["probes"]:
    L, R, L2, R2 = a >> 4, a & 15, b >> 4, b & 15
    F.setdefault(R, []).append(L ^ L2)
    G.setdefault(L2, []).append(R ^ R2)
for t in (F, G):
    for k, v in t.items():
        if len(set(v)) > 1:
            print("conflict", k, v)
        t[k] = max(set(v), key=v.count)
out = []
for b in o["target"]:
    L2, R2 = b >> 4, b & 15
    R = R2 ^ G[L2]
    out.append((L2 ^ F[R]) << 4 | R)
check(c, bytes(out).rstrip(b"\0").decode())
