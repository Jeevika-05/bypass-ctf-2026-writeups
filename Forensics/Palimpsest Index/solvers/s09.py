"""Solvers for record 9 puzzle types."""
import collections
import heapq
import json


def violet_transit(header, files):
    d = json.loads(files["network.json"])
    out = collections.defaultdict(list)
    for e in d["edges"]:
        out[e[1]].append(e)
    first, second = d["checkpoints"]
    goal = d["nodes"][-1]
    all_colors = sum(1 << c for c in {e[7] for e in d["edges"]})
    start = d["nodes"][0]
    queue = [(0, 0, (start,), "", 0, 0, -1, 1 if start == first else 0, 0)]
    labels = collections.defaultdict(list)
    while queue:
        cost, time, path, voucher, energy, risk, color, stage, mask = heapq.heappop(queue)
        node = path[-1]
        if node == goal and stage == 2 and voucher and mask == all_colors:
            return "%s|%s|%d|%d" % (">".join(path), voucher, cost, time)
        key = (node, color, stage, bool(voucher), mask)
        if any(c <= cost and t <= time and en <= energy and r <= risk and (c < cost or (p, v) <= (path, voucher))
               for c, t, en, r, p, v in labels[key]):
            continue
        labels[key].append((cost, time, energy, risk, path, voucher))
        for eid, _, dest, toll, duration, e_cost, r_cost, c, period, phase, span in out[node]:
            depart = time
            while (depart - phase) % period >= span:
                depart += 1
            arrive, en, r = depart + duration, energy + e_cost, risk + r_cost
            if arrive > d["deadline"] or en > d["energy"] or r > d["risk"]:
                continue
            fee = d["change_fee"] if color not in (-1, c) else 0
            next_stage = stage
            if stage == 0 and dest == first:
                next_stage = 1
            elif stage == 1 and dest == second:
                next_stage = 2
            choices = [(toll, voucher)]
            if stage >= 1 and not voucher and c == d["permit_color"]:
                choices.append((max(0, toll - d["permit_discount"]), eid))
            for paid, used in choices:
                heapq.heappush(queue, (cost + paid + fee, arrive, path + (dest,), used, en, r, c,
                                       next_stage, mask | 1 << c))
    raise ValueError("no route")


def matching_vault(header, files):
    left = json.loads(files["left-register.json"])["records"]
    d = json.loads(files["right-register.json"])
    calibration = d["calibration"]
    transform = []
    for j in range(5):
        options = []
        for i in range(5):
            for s in (1, -1):
                offset, votes = collections.Counter(b[j] - s * a[i] for a, b in calibration).most_common(1)[0]
                options.append((votes, i, s, offset))
        options.sort(reverse=True)
        assert options[0][0] > options[1][0], options[:2]
        transform.append(options[0][1:])
    assert sorted(t[0] for t in transform) == list(range(5))
    pairs = []
    used = set()
    for rec in left:
        image = [s * rec["signature"][i] + off for i, s, off in transform]
        hits = [r["id"] for r in d["records"] if sum(x == y for x, y in zip(image, r["signature"])) >= 4]
        assert len(hits) == 1, (rec["id"], hits)
        used.add(hits[0])
        pairs.append((rec["id"], hits[0]))
    assert len(used) == len(left)
    return ",".join("%s:%s" % p for p in sorted(pairs))


SOLVERS = {"Violet Transit: Curfew Network": violet_transit, "Matching Vault": matching_vault}
