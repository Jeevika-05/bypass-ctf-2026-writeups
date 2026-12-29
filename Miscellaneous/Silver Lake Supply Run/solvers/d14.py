# Repair crews: weighted interval scheduling per crew (next start >= end + cooldown)
def solve(rec):
    d = rec["data"]; total = 0
    for crew, cd in enumerate(d["cooldown"]):
        J = sorted((e, s, v) for s, e, v, c in d["jobs"] if c == crew); best = []
        for i, (e, s, v) in enumerate(J):
            here = v + max([best[k] for k in range(i) if J[k][0] + cd <= s], default=0)
            best.append(max(here, best[-1] if best else 0) if False else here)
        total += max(best, default=0)
    return total
