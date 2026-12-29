"""Solvers for record 38 puzzle types ("Causal Order" is reused from record 24)."""
import collections
import json


def copper_ledger(header, files):
    balances = json.loads(files["balances.json"])
    clearing = json.loads(files["clearing.json"])
    merchant = json.loads(files["merchant.json"])
    rates = clearing["rates"]

    def convert(amount, rate):
        n, d = rates[rate]
        return (2 * n * amount + d) // (2 * d)

    def dedupe(items):
        out = {}
        for item in items:
            assert out.setdefault(item["id"], item) == item, item["id"]
        return list(out.values())

    offsets = collections.defaultdict(collections.Counter)
    for c in clearing["clock_calibration"]:
        offsets[c["terminal"]][c["raw"] - c["trusted"]] += 1
    offset = {t: v.most_common(1)[0][0] for t, v in offsets.items()}
    payments = dedupe(merchant["events"])
    credits = collections.defaultdict(list)
    for c in dedupe(clearing["credits"]):
        key = c["terminal"], c["auth"], c["rate"], c["settled_minor"]
        credits[key].append((c["raw_time"] - offset[c["terminal"]], c["destination"]))
    grouped = collections.defaultdict(list)
    for p in payments:
        grouped[p["terminal"], p["auth"], p["rate"], convert(p["minor"], p["rate"])].append(p)
    assert set(grouped) == set(credits)
    balance = dict(balances["opening"])
    matched = {}
    for key, group in grouped.items():
        group.sort(key=lambda p: p["time"])
        others = sorted(credits[key])
        assert len(group) == len(others), key
        for p, (when, destination) in zip(group, others):
            assert when - p["time"] in (0, 1), (p, when)
            matched[p["id"]] = (p, destination)
            balance[p["source"]] -= p["minor"]
            balance[destination] += convert(p["minor"], p["rate"])
    for r in dedupe(merchant["refunds"]):
        p, destination = matched[r["payment"]]
        balance[p["source"]] += r["minor"]
        balance[destination] -= convert(r["minor"], p["rate"])
    wrong = ["%s:%d" % (a, v - balance[a]) for a, v in sorted(balances["reported_close"].items()) if v != balance[a]]
    assert len(wrong) == 11, len(wrong)
    return ",".join(wrong)


SOLVERS = {"Copper Ledger: Split Settlement": copper_ledger}
