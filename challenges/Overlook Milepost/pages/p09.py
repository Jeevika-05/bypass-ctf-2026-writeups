"""Note 9: quadratic assignment by branch and bound."""


def solve(page):
    j = page["evidence"][0]["json"]
    P, D = j["placement"], j["distance"]
    F = j.get("interaction") or j.get("interactions") or j.get("flow")
    n = len(P)
    assert min(min(r) for r in F) >= 0
    best = [float("inf"), None, 0]

    def rec(assign, free, cost):
        rest = [i for i in range(n) if i not in assign]
        if not rest:
            if cost < best[0]:
                best[:] = [cost, dict(assign), 1]
            elif cost == best[0]:
                best[2] += 1
            return
        bound, pick = cost, None
        for i in rest:
            opts = sorted((P[i][s] + sum(F[i][k]*D[s][t] for k, t in assign.items()), s)
                          for s in free if P[i][s] is not None)
            if not opts:
                return
            bound += opts[0][0]
            if pick is None or len(opts) < len(pick[1]):
                pick = (i, opts)
        if bound > best[0]:
            return
        i, opts = pick
        for extra, s in opts:
            assign[i] = s
            rec(assign, free - {s}, cost + extra)
            del assign[i]

    rec({}, set(range(n)), 0)
    assert best[2] == 1, best
    return ",".join(str(best[1][i]) for i in range(n)) + "|%d" % best[0]
