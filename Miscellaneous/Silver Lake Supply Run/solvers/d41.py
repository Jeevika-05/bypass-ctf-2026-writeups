# Multi-signature route: Dijkstra over (node, stamp mask); heap order gives smallest mask on ties
import heapq
def solve(rec):
    d = rec["data"]; pq = [(0, 0, d["start"])]; seen = set()
    while pq:
        c, m, u = heapq.heappop(pq)
        if u == d["finish"] and bin(m).count("1") >= d["required_distinct"]: return [c, m]
        if (u, m) in seen: continue
        seen.add((u, m))
        for a, b, w, s in d["edges"]:
            if a == u: heapq.heappush(pq, (c + w, m | 1 << s, b))
