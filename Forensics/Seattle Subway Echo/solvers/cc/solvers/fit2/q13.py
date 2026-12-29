"""Batch 13: min-cost stable matching (exhaustive over 9! bijections) and projection grid with 7 damaged readings (CP-SAT)."""
import itertools
from ortools.sat.python import cp_model


def matching(case):
    j = case["observations"][0]["json"]
    n = 9
    lp, rp, cost = j["left_preferences"], j["right_preferences"], j["costs"]
    lr = [{r: k for k, r in enumerate(p)} for p in lp]
    rr = [{l: k for k, l in enumerate(p)} for p in rp]
    best = None
    for perm in itertools.permutations(range(n)):
        inv = [0] * n
        for l, r in enumerate(perm):
            inv[r] = l
        stable = True
        for l in range(n):
            for r in range(n):
                if r != perm[l] and lr[l][r] < lr[l][perm[l]] and rr[r][l] < rr[r][inv[r]]:
                    stable = False
                    break
            if not stable:
                break
        if stable:
            key = (sum(cost[l][perm[l]] for l in range(n)), perm)
            if best is None or key < best:
                best = key
    return "%d|%s" % (best[0], ",".join(map(str, best[1])))


def projection(case):
    j = case["observations"][0]["json"]
    W, H, mx = j["width"], j["height"], j["max_cell"]
    m = cp_model.CpModel()
    x = [m.NewIntVar(0, mx, "x%d" % i) for i in range(W * H)]
    for r in range(H):
        m.Add(sum(x[r * W:(r + 1) * W]) == j["row_totals"][r])
    for c in range(W):
        m.Add(sum(x[r * W + c] for r in range(H)) == j["column_totals"][c])
    bad = []
    for ms in j["measurements"]:
        b = m.NewBoolVar("bad_" + ms["id"])
        expr = sum(w * x[i] for i, w in enumerate(ms["mask"]) if w)
        m.Add(expr == ms["reading"]).OnlyEnforceIf(b.Not())
        bad.append(b)
    m.Add(sum(bad) == j["faults"])
    sv = cp_model.CpSolver(); sv.parameters.num_workers = 8
    assert sv.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    grid = [sv.Value(v) for v in x]
    dmg = [ms["id"] for ms, b in zip(j["measurements"], bad) if sv.Value(b)]
    # exact recheck: damaged = those whose reading disagrees
    wrong = [ms["id"] for ms in j["measurements"] if sum(w * grid[i] for i, w in enumerate(ms["mask"])) != ms["reading"]]
    assert len(wrong) == j["faults"], (wrong, dmg)
    # uniqueness of the (grid, damaged set)
    lits = [v.Not() if g else v for v, g in zip(bad, [sv.Value(b) for b in bad])]
    diff = [m.NewBoolVar("") for _ in x]
    for v, d, g in zip(x, diff, grid):
        m.Add(v != g).OnlyEnforceIf(d); m.Add(v == g).OnlyEnforceIf(d.Not())
    m.AddBoolOr(diff + lits)
    st = sv.Solve(m)
    print("  projection uniqueness:", sv.StatusName(st))
    assert st == cp_model.INFEASIBLE
    return "%s|%s" % ("".join(map(str, grid)), ",".join(sorted(wrong)))


SOLVERS = [matching, projection]
