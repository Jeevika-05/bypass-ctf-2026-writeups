"""Batch 9: postfix calculator (same solver as the first notebook's) and a cage-sum Latin square (CP-SAT)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
from ortools.sat.python import cp_model


def postfix(case):
    return common.load("postfix").solve({"evidence": [{"json": case["observations"][0]["json"]}]})


def cages(case):
    j = case["observations"][0]["json"]
    n = j["size"]
    m = cp_model.CpModel()
    x = [m.NewIntVar(1, n, "x%d" % i) for i in range(n * n)]
    for r in range(n):
        m.AddAllDifferent(x[r * n:(r + 1) * n])
        m.AddAllDifferent([x[c * n + r] for c in range(n)])
    for cg in j["cages"]:
        m.Add(sum(x[c] for c in cg["cells"]) == cg["sum"])
    for c, d in j["givens"]:
        m.Add(x[c] == d)
    sv = cp_model.CpSolver()
    assert sv.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    sol = [sv.Value(v) for v in x]
    diff = m.NewBoolVar("d")
    m.AddBoolOr([x[i] != sol[i] if False else m.NewBoolVar("") for i in range(0)] or [diff])
    # uniqueness: forbid the found grid
    lits = []
    for i in range(n * n):
        b = m.NewBoolVar("")
        m.Add(x[i] != sol[i]).OnlyEnforceIf(b)
        m.Add(x[i] == sol[i]).OnlyEnforceIf(b.Not())
        lits.append(b)
    m.AddBoolOr(lits)
    m.Add(diff == 1)
    assert sv.Solve(m) == cp_model.INFEASIBLE, "not unique"
    return "".join(map(str, sol))


SOLVERS = [postfix, cages]
