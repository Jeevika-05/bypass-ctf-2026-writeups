"""Solvers for record 10 puzzle types."""
import itertools
import json


def mutual_preference(header, files):
    d = json.loads(files["preferences.json"])
    lp, rp, costs = d["left_preferences"], d["right_preferences"], d["costs"]
    n = len(lp)
    lr = [{v: k for k, v in enumerate(p)} for p in lp]
    rr = [{v: k for k, v in enumerate(p)} for p in rp]
    best = None
    for match in itertools.permutations(range(n)):
        total = sum(costs[i][match[i]] for i in range(n))
        if best and (total, match) >= best:
            continue
        partner = {r: l for l, r in enumerate(match)}
        if any(lr[l][r] < lr[l][match[l]] and rr[r][l] < rr[r][partner[r]] for l in range(n) for r in range(n)):
            continue
        best = (total, match)
    return "%d|%s" % (best[0], ",".join(map(str, best[1])))


def fragmented_seating(header, files):
    d = json.loads(files["seating.json"])
    test = {
        "distance": lambda a, b, v: abs(a - b) == v,
        "before": lambda a, b, v: a < b,
        "parity": lambda a, b, v: abs(a - b) % 2 == v,
        "gap": lambda a, b, v: abs(a - b) >= v,
    }
    names = d["names"]
    rules = [(names.index(c["a"]), names.index(c["b"]), test[c["kind"]], c["value"]) for c in d["constraints"]]
    found = [slots for slots in itertools.permutations(range(len(names)))
             if all(f(slots[a], slots[b], v) for a, b, f, v in rules)]
    assert len(found) == 1, len(found)
    return ",".join(name for _, name in sorted(zip(found[0], names)))


SOLVERS = {"Mutual Preference": mutual_preference, "Fragmented Seating": fragmented_seating}
