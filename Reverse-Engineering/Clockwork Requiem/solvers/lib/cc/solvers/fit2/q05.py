"""Batch 5: exact-sum subset selection (meet in the middle) and a quadratic-assignment placement (CP-SAT)."""
import itertools
from ortools.sat.python import cp_model


def inventory(case):
    j = case["observations"][0]["json"]
    classes = sorted({i["class"] for i in j["items"]})
    assert len(classes) == len(j["class_counts"])
    groups = []
    for cl, k in zip(classes, j["class_counts"]):
        items = [i for i in j["items"] if i["class"] == cl]
        groups.append([(sum(i["mass"] for i in c), sum(i["flux"] for i in c), [i["id"] for i in c])
                       for c in itertools.combinations(items, k)])

    def combine(gs):
        acc = {(0, 0): [[]]}
        for g in gs:
            nxt = {}
            for (m, f), lists in acc.items():
                for dm, df, ids in g:
                    nxt.setdefault((m + dm, f + df), []).extend(l + ids for l in lists)
            acc = nxt
        return acc
    left, right = combine(groups[:3]), combine(groups[3:])
    sols = []
    for (m, f), lists in right.items():
        for a in left.get((j["total_mass"] - m, j["total_flux"] - f), []):
            for b in lists:
                sols.append(sorted(a + b))
    assert len(sols) == 1, len(sols)
    return ",".join(sols[0])


def placement(case):
    """Exact branch and bound: instruments in order, bound = cost so far + sum over unplaced of their cheapest feasible
    (fixed cost + interaction with already placed instruments) site. All terms are non-negative."""
    j = case["observations"][0]["json"]
    n = len(j["placement"])
    D, P, W = j["distance"], j["placement"], j["interaction"]
    INF = 10 ** 9
    Pc = [[INF if v is None else v for v in row] for row in P]
    order = sorted(range(n), key=lambda i: -sum(W[i]))
    best = [INF, None]
    count = [0]

    def dfs(k, assign, used, cost):
        if k == n:
            if cost < best[0]:
                best[0], best[1] = cost, dict(assign); count[0] = 1
            elif cost == best[0]:
                count[0] += 1
            return
        i = order[k]
        cands = []
        for s in range(n):
            if used >> s & 1 or Pc[i][s] >= INF:
                continue
            add = Pc[i][s] + sum(W[i][o] * D[s][assign[o]] for o in assign)
            cands.append((add, s))
        cands.sort()
        for add, s in cands:
            c = cost + add
            if c > best[0]:
                continue
            assign[i] = s
            bound = c
            for r in order[k + 1:]:
                bound += min((Pc[r][t] + sum(W[r][o] * D[t][assign[o]] for o in assign)
                              for t in range(n) if not (used | 1 << s) >> t & 1 and Pc[r][t] < INF), default=INF)
                if bound > best[0]:
                    break
            if bound <= best[0]:
                dfs(k + 1, assign, used | 1 << s, c)
            del assign[i]
    dfs(0, {}, 0, 0)
    assert count[0] == 1, "optimum count %d" % count[0]
    assign = [best[1][i] for i in range(n)]
    cost = sum(P[i][assign[i]] for i in range(n)) + sum(W[i][k] * D[assign[i]][assign[k]] for i in range(n) for k in range(i + 1, n))
    assert cost == best[0]
    return "%s|%d" % (",".join(map(str, assign)), cost)


SOLVERS = [inventory, placement]
