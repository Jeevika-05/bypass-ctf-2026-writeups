import itertools, zlib
from common import *

f = load(3)

# ---- Unwritten Parities: GF(2) elimination ----
c = f["Unwritten Parities"]
o = obs(c, "parity-card.json")
N = o["width"] ** 2
known = {int(k): v for k, v in o["known"].items()}
piv = {}
for eq in o["parities"]:
    mask, rhs = 0, eq["parity"]
    for i in eq["cells"]:
        if i in known:
            rhs ^= known[i]
        else:
            mask ^= 1 << i
    for bit, (m, r) in piv.items():
        if mask >> bit & 1:
            mask, rhs = mask ^ m, rhs ^ r
    if mask:
        b = mask.bit_length() - 1
        for bit, (m, r) in list(piv.items()):
            if m >> b & 1:
                piv[bit] = (m ^ mask, r ^ rhs)
        piv[b] = (mask, rhs)
    else:
        assert rhs == 0
assert len(piv) == N - len(known), "not unique"
grid = "".join(str(known[i] if i in known else piv[i][1]) for i in range(N))
print("crc", zlib.crc32(grid.encode()) == o["checksum"])
check(c, grid)
for r in range(13):
    print(grid[13 * r:13 * r + 13].replace("0", "  ").replace("1", "##"))

# ---- Cipher Cages ----
c = f["Cipher Cages"]
o = obs(c, "cages.json")
n = o["size"]
cages = o["cages"]
cage_of = {}
for cg in cages:
    for i in cg["cells"]:
        cage_of.setdefault(i, []).append(cg)
peers = [[j for j in range(n * n) if j != i and (j // n == i // n or j % n == i % n)] for i in range(n * n)]
sols = []


def candidates(g, i):
    used = {g[j] for j in peers[i]}
    out = []
    for d in range(1, n + 1):
        if d in used:
            continue
        for cg in cage_of.get(i, []):
            rest = [g[j] for j in cg["cells"] if j != i]
            left = cg["sum"] - d - sum(v for v in rest if v)
            empty = rest.count(0)
            if not empty <= left <= n * empty:
                break
        else:
            out.append(d)
    return out


def search(g):
    if len(sols) > 1:
        return
    best = None
    for i in range(n * n):
        if not g[i]:
            cs = candidates(g, i)
            if best is None or len(cs) < len(best[1]):
                best = (i, cs)
                if len(cs) < 2:
                    break
    if best is None:
        sols.append("".join(map(str, g)))
        return
    for d in best[1]:
        g[best[0]] = d
        search(g)
        g[best[0]] = 0


g = [0] * (n * n)
for i, d in o["givens"]:
    g[i] = d
search(g)
print("solutions", len(sols))
check(c, sols[0])
