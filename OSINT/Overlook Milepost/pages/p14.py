"""Note 14: three-budget knapsack by dynamic programming over used-cost vectors."""


def solve(page):
    j = page["evidence"][0]["json"]
    B = j["budgets"]
    states = {(0, 0, 0): (0, ())}          # cost -> (-value, ids)
    for it in sorted(j["items"], key=lambda i: i["id"]):
        for cost, (neg, ids) in list(states.items()):
            new = tuple(a + b for a, b in zip(cost, it["costs"]))
            if all(a <= b for a, b in zip(new, B)):
                cand = (neg - it["value"], ids + (it["id"],))
                if new not in states or cand < states[new]:
                    states[new] = cand
    neg, ids = min(states.values())
    return "%d|%s" % (-neg, ",".join(ids))
