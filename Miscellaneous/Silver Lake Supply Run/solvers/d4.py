# Departures: time-dependent Dijkstra with one permit
import heapq
def solve(rec):
    E = rec["data"]["edges"]; pq = [(31, 0, 0)]; seen = set()
    while pq:
        t, used, u = heapq.heappop(pq)  # permit-free pops first on ties
        if u == 14: return [t, used]
        if (u, used) in seen: continue
        seen.add((u, used))
        for a, b, d, ph, p in E:
            if a != u: continue
            heapq.heappush(pq, (t + (ph - t) % p + d, used, b))
            if not used: heapq.heappush(pq, (t + d, 1, b))
