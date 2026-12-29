"""Note 7: infer gate schedules from noisy observations, then reuse the note 6 route search."""
from p06 import solve as route


def solve(page):
    ev = {e["name"]: e["json"] for e in page["evidence"]}
    exp, net = ev["gate-experiments.json"], ev["network.json"]
    lo, hi = exp["period_range"]
    gates = {}
    for g in exp["gates"]:
        fits = [(p, a, s) for p in range(lo, hi+1) for a in range(p) for s in range(1, p)
                if sum(((t-a) % p < s) != bool(v) for t, v in g["observations"]) == g["faults"]]
        assert len(fits) == 1, (g["gate"], fits)
        gates[g["gate"]] = fits[0]
    net = dict(net, edges=[e[:8] + list(gates[e[8]]) for e in net["edges"]])
    schedules = ";".join("%s:%d,%d,%d" % ((k,) + gates[k]) for k in sorted(gates))
    return schedules + "|" + route({"evidence": [{"name": "network.json", "json": net}]})
