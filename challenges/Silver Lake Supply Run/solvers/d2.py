# Rooted stores: tree knapsack (connected subset containing the root)
def solve(rec):
    d = rec["data"]
    par, cost, val, B = d["parent"], d["cost"], d["value"], d["budget"]
    kids = [[j for j, p in enumerate(par) if p == i] for i in range(len(par))]

    def dp(u):  # {spent: best value} for chosen subsets containing u
        t = {cost[u]: val[u]} if cost[u] <= B else {}
        for c in kids[u]:
            sub = dp(c)
            new = dict(t)
            for a, v in t.items():
                for b, w in sub.items():
                    if a + b <= B and v + w > new.get(a + b, -1):
                        new[a + b] = v + w
            t = new
        return t

    t = dp(par.index(None))
    best = max(t.values())
    return [best, min(c for c, v in t.items() if v == best)]
