import functools, sys
from common import *
sys.path.insert(0, ROOT)
from solve import solve_linear

f = load(7)

c = f["Orphan Recurrence"]
o = obs(c, "observations.json")
p, probes, target = o["p"], o["probes"], o["terminal"]
good = lambda s, a: all(sum(x * y for x, y in zip(a, s[i:i + 9])) % p == s[i + 9] for i in range(len(s) - 9))
for s in probes:
    a = solve_linear([s[i:i + 9] for i in range(len(s) - 9)], s[9:], p)
    if a and sum(good(t, a) for t in probes) >= 11:
        break
assert good(target, a)
s = list(target)
while len(s) < 120:                                   # run the recurrence backwards
    head = s[:8]
    last = s[8]
    s.insert(0, (last - sum(x * y for x, y in zip(a[1:], head))) * pow(a[0], -1, p) % p)
check(c, ",".join(map(str, s[:9])))

c = f["Weighted Syntax"]
o = obs(c, "parse.json")
T = o["terminals"]


@functools.lru_cache(None)
def best(sym, i, j):
    if j - i == 1:
        return (o["leaf_costs"][sym][T[i]], "%s(%d)" % (sym, T[i]))
    out = (float("inf"), "")
    for par, l, r, cost in o["rules"]:
        if par == sym:
            for k in range(i + 1, j):
                a, b = best(l, i, k), best(r, k, j)
                out = min(out, (a[0] + b[0] + cost, "%s(%s,%s)" % (sym, a[1], b[1])))
    return out


root = o.get("root") or o.get("start")
cost, tree = best(root, 0, len(T))
check(c, "%d|%s" % (cost, tree))
