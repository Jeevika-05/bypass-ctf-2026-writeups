import itertools, random, sys
from common import *
sys.path.insert(0, ROOT)
from solve import solve_linear

f = load(16)

c = f["Column Cipher"]
o = obs(c, "observations.json")
W = 7
blocks = [(a[k:k + W], b[k:k + W]) for a, b in o["probes"] for k in range(0, len(a), W)]


def consistent(j, i):
    fwd, back = {}, {}
    return all(fwd.setdefault(a[j], b[i]) == b[i] and back.setdefault(b[i], a[j]) == a[j] for a, b in blocks)


perm, sub = [], {}
for i in range(W):
    cand = [j for j in range(W) if consistent(j, i)]
    assert len(cand) == 1, (i, cand)
    perm.append(cand[0])
    for a, b in blocks:
        sub[b[i]] = a[cand[0]]
target = o["target"]
msg = ""
for k in range(0, len(target), W):
    blk = [None] * W
    for i in range(W):
        blk[perm[i]] = sub[target[k + i]]
    msg += "".join(blk)
check(c, msg[:int(o["length"])])

c = f["Interaction Ghost"]
o = obs(c, "samples.json")
rows, bound, nbad = o["rows"], o["bound"], o["corrupt_rows"]
q = 1000000007
rng = random.Random(0)


def search():
    for _ in range(4000):
        for i, j in itertools.combinations(range(o["features"]), 2):
            data = [([1] + r["features"] + [r["features"][i] * r["features"][j]], r["output"]) for r in rows]
            s = rng.sample(data, 8)
            v = solve_linear([x for x, _ in s], [y for _, y in s], q)
            if not v:
                continue
            v = [a if a <= q // 2 else a - q for a in v]
            if all(abs(a) <= bound for a in v):
                bad = [r["id"] for r, (x, y) in zip(rows, data) if sum(a * b for a, b in zip(x, v)) != y]
                if len(bad) == nbad:
                    return i, j, v, sorted(bad)


i, j, v, bad = search()
check(c, "%d,%d|%s|%s" % (i, j, ",".join(map(str, v)), ",".join(bad)))
