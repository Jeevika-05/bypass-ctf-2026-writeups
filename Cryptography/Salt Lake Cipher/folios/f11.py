import sys
from common import *
sys.path.insert(0, ROOT)
from solve import berlekamp_welch, peval, pmul, padd, sqrt_mod, trim

f = load(11)

c = f["Rotated Bit Bus"]
o = obs(c, "observations.json")
probes, N = o["probes"], len(o["probes"])
col = lambda k, i: [(row[k] >> i & 1) for row in probes]
ham = lambda a, b: sum(u != v for u, v in zip(a, b))
perm, mask = [], []
for i in range(32):
    y = col(1, i)
    d, j, m = min((ham(y, [b ^ m for b in col(0, j)]), j, m) for j in range(32) for m in (0, 1))
    perm.append(j)
    mask.append(m)
assert len(set(perm)) == 32
out = b""
for t in o["target"]:
    out += sum(((t >> i & 1) ^ mask[i]) << perm[i] for i in range(32)).to_bytes(4, "little")
check(c, out.rstrip(b"\0").decode())

c = f["Parity Cathedral: Twin Choirs"]
o = obs(c, "paired-shares.json")
p, rows = o["modulus"], o["rows"]
pts = [(r["x"], sum(r["unordered_pair"]) % p, r["unordered_pair"][0] * r["unordered_pair"][1] % p) for r in rows if r["unordered_pair"]]
S = berlekamp_welch([(x, s) for x, s, _ in pts], 7, 9, p)
T = berlekamp_welch([(x, t) for x, _, t in pts], 14, 9, p)
D = trim(padd(pmul(S, S, p), [-4 * v for v in T], p))
n = (len(D) - 1) // 2
e = [0] * (n + 1)
e[n] = sqrt_mod(D[-1], p)[0]
for k in range(n - 1, -1, -1):
    e[k] = (D[n + k] - sum(e[i] * e[n + k - i] for i in range(k + 1, n))) * pow(2 * e[n], -1, p) % p
assert trim(pmul(e, e, p)) == D
half = pow(2, -1, p)
A, B = sorted([[(s + sg * d) * half % p for s, d in zip(S, e + [0] * 8)] for sg in (1, -1)])
bad = sorted(x for x, s, t in pts if peval(S, x, p) != s or peval(T, x, p) != t)
print("rows", len(rows), "bad", len(bad))
check(c, "|".join(",".join(map(str, v)) for v in (A, B, bad)))
