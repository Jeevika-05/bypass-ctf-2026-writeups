"""Solvers for record 16 puzzle types."""
import collections
import json


def hidden_dendrite(header, files):
    d = json.loads(files["echo-ranges.json"])
    seen = collections.defaultdict(list)
    for replicate in d["replicates"]:
        a, b, h = replicate
        seen[frozenset((a, b))].append(h)
    height = {}
    for pair, values in seen.items():
        value, votes = collections.Counter(values).most_common(1)[0]
        assert votes >= 5, (pair, values)
        height[pair] = value
    n = len(d["leaves"])
    assert len(height) == n * (n - 1) // 2
    cluster = {leaf: frozenset([leaf]) for leaf in d["leaves"]}
    merges = []
    for h in sorted(set(height.values())):
        groups = {cluster[leaf] for pair, v in height.items() if v == h for leaf in pair}
        merged = frozenset().union(*groups)
        assert len(groups) == 2
        for leaf in merged:
            cluster[leaf] = merged
        merges.append("%d:%s" % (h, ",".join(sorted(merged))))
    assert len(merges) == n - 1
    return ";".join(merges)


def threefold_budget(header, files):
    d = json.loads(files["budgets.json"])
    budget = d.get("budgets") or d.get("budget") or d["limits"]
    best = {(0, 0, 0): (0, ())}  # used costs -> (benefit, ids)

    def better(a, b):
        return a[0] > b[0] or (a[0] == b[0] and a[1] < b[1])

    for item in sorted(d["items"], key=lambda i: i["id"]):
        for used, (value, ids) in list(best.items()):
            new = tuple(u + c for u, c in zip(used, item["costs"]))
            if all(u <= limit for u, limit in zip(new, budget)):
                cand = (value + item["value"], ids + (item["id"],))
                if new not in best or better(cand, best[new]):
                    best[new] = cand
    value, ids = min(best.values(), key=lambda v: (-v[0], v[1]))
    return "%d|%s" % (value, ",".join(ids))


SOLVERS = {"Hidden Dendrite": hidden_dendrite, "Threefold Budget": threefold_budget}
