# Dispatch deadlines: every subset, feasible iff earliest-deadline-first meets all deadlines
def solve(rec):
    d = rec["data"]; p, dl, v = d["duration"], d["deadline"], d["value"]; n = len(p); best = None
    order = sorted(range(n), key=lambda i: dl[i])
    for m in range(1 << n):
        t = profit = 0
        for i in order:
            if m >> i & 1:
                t += p[i]; profit += v[i]
                if t > dl[i]: break
        else:
            key = (-profit, t, m)
            if best is None or key < best: best = key
    return [-best[0], best[1], best[2]]
