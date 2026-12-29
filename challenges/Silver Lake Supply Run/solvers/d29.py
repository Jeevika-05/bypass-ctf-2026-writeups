# Emergency gate network: Dijkstra over (node, fuel, portal used)
import heapq
def solve(rec):
    d = rec["data"]; P = d["portals"]; B = d["fuel_budget"]; pq = [(0, 0, 0, 0)]; seen = set()
    while pq:
        t, f, used, u = heapq.heappop(pq)
        if u == d["nodes"] - 1: return [t, f, used]
        if (u, f, used) in seen: continue
        seen.add((u, f, used))
        for a, b, w, c in d["edges"]:
            if a == u and f + c <= B: heapq.heappush(pq, (t + w, f + c, used, b))
        if not used and u in P:
            for b in P:
                if b != u: heapq.heappush(pq, (t + 3, f, 1, b))
