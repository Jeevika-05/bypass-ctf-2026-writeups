"""Batch 4: nonogram with erased runs (CP-SAT, needs `pip install ortools`) and a single-cycle permutation."""
import hashlib
from ortools.sat.python import cp_model


def nonogram(case):
    j = case["observations"][0]["json"]
    n = j["size"]
    m = cp_model.CpModel()
    x = [[m.NewBoolVar("x%d_%d" % (r, c)) for c in range(n)] for r in range(n)]

    def line(cells, clue, tag):
        runs, total = clue["runs"], clue["total"]
        starts, lens, parts = [], [], []
        for i, L in enumerate(runs):
            s = m.NewIntVar(0, n - 1, "%s_s%d" % (tag, i))
            l = m.NewIntVar(1, n, "%s_l%d" % (tag, i)) if L is None else m.NewConstant(L)
            starts.append(s); lens.append(l)
        m.Add(starts[0] >= 0)
        for i in range(len(runs) - 1):
            m.Add(starts[i + 1] >= starts[i] + lens[i] + 1)
        m.Add(starts[-1] + lens[-1] <= n)
        m.Add(sum(lens) == total)
        for c in range(n):
            ins = []
            for i in range(len(runs)):
                b = m.NewBoolVar("")
                ge = m.NewBoolVar(""); lt = m.NewBoolVar("")
                m.Add(starts[i] <= c).OnlyEnforceIf(ge); m.Add(starts[i] > c).OnlyEnforceIf(ge.Not())
                m.Add(starts[i] + lens[i] > c).OnlyEnforceIf(lt); m.Add(starts[i] + lens[i] <= c).OnlyEnforceIf(lt.Not())
                m.AddBoolAnd([ge, lt]).OnlyEnforceIf(b); m.AddBoolOr([ge.Not(), lt.Not()]).OnlyEnforceIf(b.Not())
                ins.append(b)
            m.Add(cells[c] == sum(ins))
    for r in range(n):
        line([x[r][c] for c in range(n)], j["rows"][r], "r%d" % r)
    for c in range(n):
        line([x[r][c] for r in range(n)], j["columns"][c], "c%d" % c)
    h = n // 2
    for q, (r0, c0) in zip(j["quadrants"], [(0, 0), (0, h), (h, 0), (h, h)]):
        m.Add(sum(x[r][c] for r in range(r0, r0 + h) for c in range(c0, c0 + h)) == q)
    m.Add(sum(x[i][i] for i in range(n)) == j["diagonals"][0])
    m.Add(sum(x[i][n - 1 - i] for i in range(n)) == j["diagonals"][1])
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 8
    assert solver.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    board = [[solver.Value(x[r][c]) for c in range(n)] for r in range(n)]
    # uniqueness: forbid this board
    m.AddBoolOr([x[r][c].Not() if board[r][c] else x[r][c] for r in range(n) for c in range(n)])
    other = solver.Solve(m)
    print("  nonogram uniqueness check:", solver.StatusName(other))
    assert other == cp_model.INFEASIBLE
    return "".join(str(v) for row in board for v in row)


def adjacent(case):
    j = case["observations"][0]["json"]
    n = len(j["probes"])
    q = {x: y for x, y, _ in j["probes"]}        # q = p^k
    p = {q[x]: r for x, _, r in j["probes"]}     # p(p^k(x)) = p^(k+1)(x)
    assert len(p) == n
    pre = {v: k for k, v in p.items()}
    assert len(pre) == n
    answer = ",".join(str(pre[t]) for t in j["target"])
    assert hashlib.sha256(answer.encode()).hexdigest() == j["answer_sha256"]
    return answer


SOLVERS = [nonogram, adjacent]
