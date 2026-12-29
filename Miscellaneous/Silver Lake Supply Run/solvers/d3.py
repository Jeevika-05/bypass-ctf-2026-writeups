# Fuel voucher: Dijkstra over (node, fuel, voucher used)
import heapq
def solve(rec):
    d = rec["data"]; tank = d["tank"]; st = {int(k): v for k, v in d["stations"].items()}
    pq = [(0, -tank, 0, 0)]; seen = set()
    while pq:
        t, nf, u, used = heapq.heappop(pq); f = -nf
        if u == 12:
            return [t, f]
        if (u, f, used) in seen: continue
        seen.add((u, f, used))
        if u in st:
            if f < tank: heapq.heappush(pq, (t + st[u], -(f + 1), u, used))
            if not used: heapq.heappush(pq, (t + 1, -tank, u, 1))
        for a, b, m, c in d["edges"]:
            if a == u and c <= f: heapq.heappush(pq, (t + m, -(f - c), b, used))
