"""Solvers for record 37 puzzle types."""
import collections
import heapq
import json


def polyform_foundry(header, files):
    d = json.loads(files["foundry.json"])
    w, h = d["width"], d["height"]
    holes = {tuple(c) for c in d["holes"]}
    board = {(x, y) for y in range(h) for x in range(w)} - holes
    anchors = {k: tuple(v) for k, v in d["anchors"].items()}
    placements = []  # (piece, cell set)
    for name, cells in d["pieces"].items():
        shapes = set()
        for flip in (1, -1):
            pts = [(flip * x, y) for x, y in cells]
            for _ in range(4):
                pts = [(-y, x) for x, y in pts]
                mx, my = min(x for x, _ in pts), min(y for _, y in pts)
                shapes.add(frozenset((x - mx, y - my) for x, y in pts))
        others = {a for k, a in anchors.items() if k != name}
        for shape in shapes:
            for dx in range(w):
                for dy in range(h):
                    cells_at = frozenset((x + dx, y + dy) for x, y in shape)
                    if cells_at <= board and anchors[name] in cells_at and not cells_at & others:
                        placements.append((name, cells_at))
    solutions = []

    def search(open_cells, unused, chosen):
        if len(solutions) > 1:
            return
        if not unused:
            if not open_cells:
                solutions.append(dict(chosen))
            return
        live = [(n, c) for n, c in placements if n in unused and c <= open_cells]
        per_piece = collections.defaultdict(list)
        per_cell = collections.defaultdict(list)
        for n, c in live:
            per_piece[n].append((n, c))
            for cell in c:
                per_cell[cell].append((n, c))
        choices = min([per_piece.get(n, []) for n in unused] + [per_cell.get(cell, []) for cell in open_cells], key=len)
        for n, c in choices:
            search(open_cells - c, unused - {n}, chosen + [(n, c)])

    search(frozenset(board), frozenset(d["pieces"]), [])
    assert len(solutions) == 1, len(solutions)
    return "|".join("%s:%s" % (n, ",".join("%d.%d" % p for p in sorted(c, key=lambda p: (p[1], p[0]))))
                    for n, c in sorted(solutions[0].items()))


def blackout_timetable(header, files):
    experiments = json.loads(files["gate-experiments.json"])
    d = json.loads(files["network.json"])
    low, high = experiments["period_range"]
    gates = {}
    for g in experiments["gates"]:
        fits = [(p, a, s) for p in range(low, high + 1) for a in range(p) for s in range(1, p)
                if sum(((t - a) % p < s) != bool(v) for t, v in g["observations"]) <= g["faults"]]
        assert len(fits) == 1, (g["gate"], fits)
        gates[g["gate"]] = fits[0]
    out = collections.defaultdict(list)
    for e in d["edges"]:
        out[e[1]].append(e)
    first, second = d["checkpoints"]
    start, goal = d["nodes"][0], d["nodes"][-1]
    all_colors = sum(1 << c for c in range(4))
    queue = [(0, 0, (start,), "", 0, 0, -1, 0, 0)]
    labels = collections.defaultdict(list)
    while queue:
        cost, time, path, voucher, energy, risk, color, stage, mask = heapq.heappop(queue)
        node = path[-1]
        if node == goal and stage == 2 and voucher and mask == all_colors:
            break
        key = (node, color, stage, bool(voucher), mask)
        if any(c <= cost and t <= time and en <= energy and r <= risk and (c < cost or (p, v) <= (path, voucher))
               for c, t, en, r, p, v in labels[key]):
            continue
        labels[key].append((cost, time, energy, risk, path, voucher))
        for eid, _, dest, toll, duration, e_cost, r_cost, c, gate in out[node]:
            period, phase, span = gates[gate]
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
    else:
        raise ValueError("no route")
    schedules = ";".join("%s:%d,%d,%d" % (k, *gates[k]) for k in sorted(gates))
    return "%s|%s|%s|%d|%d" % (schedules, ">".join(path), voucher, cost, time)


SOLVERS = {"Polyform Foundry": polyform_foundry, "Blackout Timetable": blackout_timetable}
