import itertools, math, random, sys, zlib
from collections import Counter
from common import *
from common_poly import two_polys
sys.path.insert(0, ROOT)
from solve import solve_linear

f = load(12)

# ---- Prism Matrix ----
c = f["Prism Matrix"]
cal, cap = obs(c, "calibration.json"), obs(c, "capture.json")
p, n = cal["modulus"], 6
votes = Counter()
for r in cal["channel_labels"]:
    if sorted(r["canonical"]) == sorted(r["exported"]):
        votes[tuple(r["canonical"].index(v) for v in r["exported"])] += 1
perm = votes.most_common(1)[0][0]                     # exported[i] = canonical[perm[i]]
print("perm", perm, votes.most_common(2))


def canonical(v):
    out = [0] * n
    for i, j in enumerate(perm):
        out[j] = v[i]
    return out


samples = [(s["id"], s["stimulus"] + [1], canonical(s["exported"])) for s in cal["samples"]]
rng = random.Random(0)
rows = []
for k in range(n):
    data = [(x, y[k]) for _, x, y in samples]
    for _ in range(100000):
        v = solve_linear(*map(list, zip(*rng.sample(data, n + 2))), p) if False else None
        sub = rng.sample(data, n + 2)
        v = solve_linear([r for r, _ in sub], [t for _, t in sub], p)
        if v and sum(sum(a * b for a, b in zip(r, v)) % p != t for r, t in data) <= cal["sample_faults"]:
            rows.append(v)
            break
M, b = [r[:n] for r in rows], [r[n] for r in rows]
damaged = sorted(i for i, x, y in samples
                 if any(sum(a * v for a, v in zip(r, x)) % p != t for r, t in zip(rows, y)))
print("damaged", len(damaged))
prev, msg = cap["initial_feedback"], ""
for block in cap["blocks"]:
    cur = canonical(block)
    s = solve_linear(M, [(u - v) % p for u, v in zip(cur, b)], p)
    msg += "".join(cap["alphabet"][(u - v) % p] for u, v in zip(s, prev))
    prev = cur
print("crc", zlib.crc32(msg.encode()) == cap["crc32"])
check(c, "%s|%s" % (msg, ",".join(damaged)))

# ---- Field of Mirrors ----
c = f["Field of Mirrors"]
bench, mir = obs(c, "bench.json"), obs(c, "mirrors.json")
tests = bench["register_tests"]
lo, hi = bench["prime_interval"]
primes = [q for q in range(lo, hi + 1) if all(q % d for d in range(2, math.isqrt(q) + 1))]
good = [q for q in primes
        if sum((a * b_ + c_ - r) % q != 0 for a, b_, c_, r in tests) <= bench["register_faults"]]
assert len(good) == 1, good
q = good[0]
tags = bench["tag_calibration"]
for (x1, t1), (x2, t2) in itertools.combinations(tags, 2):
    g = (t1 - t2) * pow(x1 - x2, -1, q) % q
    s = (t1 - g * x1) % q
    if sum((g * x + s - t) % q != 0 for x, t in tags) <= bench["tag_faults"]:
        break
pts = [((r["tag"] - s) * pow(g, -1, q) % q, r["pair"]) for r in mir["rows"] if r["pair"]]
A, B, wrong = two_polys(pts, mir["degree"], mir["corrupted_pairs"], q)
check(c, "%d,%d,%d|%s" % (q, g, s, "|".join(",".join(map(str, v)) for v in (A, B, wrong))))
