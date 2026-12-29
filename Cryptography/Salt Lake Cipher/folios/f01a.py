import random, sys
from common import *
sys.path.insert(0, ROOT)
from solve import solve_linear, nullspace

c = load(1)["Composite Register"]
o = obs(c, "observations.json")
p, probes, target = o["p"], o["probes"], o["target"]
n = len(probes[0][0])
rng = random.Random(0)
rows = []
for k in range(n):                                  # one output coordinate at a time
    data = [(x + [1], y[k]) for x, y in probes]
    for _ in range(20000):
        sub = rng.sample(data, n + 1)
        v = solve_linear([r for r, _ in sub], [t for _, t in sub], p)
        if v and sum(sum(a * b for a, b in zip(r, v)) % p == t for r, t in data) >= len(data) - 5:
            rows.append(v)
            break
M = [r[:n] for r in rows]
t = [r[n] for r in rows]
msg = []
for y in target:
    msg += solve_linear(M, [(a - b) % p for a, b in zip(y, t)], p)
print(msg)
check(c, bytes(msg).rstrip(b"\0").decode())
