"""Note 6: resource-constrained earliest-departure route (label-setting search)."""
import heapq


def solve(page):
    j = page["evidence"][0]["json"]
    nodes, cps = j["nodes"], j["checkpoints"]
    out = {}
    for e in j["edges"]:
        out.setdefault(e[1], []).append(e)
    full = 0
    for e in j["edges"]:
        full |= 1 << e[7]
    start, goal = nodes[0], nodes[-1]
    heap = [(0, 0, (start,), "", 0, 0, 0, None)]   # cost,time,path,voucher,energy,risk,colours,last
    best = {}
    while heap:
        cost, t, path, vid, en, rk, mask, last = heapq.heappop(heap)
        u = path[-1]
        stage = 0
        for n in path:
            if stage < len(cps) and n == cps[stage]:
                stage += 1
        if u == goal and stage == 2 and vid and mask == full:
            return "%s|%s|%d|%d" % (">".join(path), vid, cost, t)
        key = (u, stage, bool(vid), mask, last)
        front = best.setdefault(key, [])
        if any(a <= t and b <= en and c <= rk and (d < cost or p <= path) for a, b, c, d, p in front):
            continue
        front.append((t, en, rk, cost, path))
        for eid, _, v, toll, dur, ee, er, col, period, phase, span in out.get(u, []):
            wait = 0
            while (t + wait - phase) % period >= span:
                wait += 1
                assert wait <= period or span > 0
                if wait > period:
                    break
            if wait > period:
                continue
            t2, en2, rk2 = t + wait + dur, en + ee, rk + er
            if t2 > j["deadline"] or en2 > j["energy"] or rk2 > j["risk"]:
                continue
            fee = j["change_fee"] if last is not None and col != last else 0
            options = [(toll, vid)]
            if not vid and stage >= 1 and col == j["permit_color"]:
                options.append((max(0, toll - j["permit_discount"]), eid))
            for price, use in options:
                heapq.heappush(heap, (cost + price + fee, t2, path + (v,), use, en2, rk2, mask | 1 << col, col))
    raise ValueError("no route")
