# Alternating checkpoints: Dijkstra over (node, last colour, visited mask)
import heapq
def solve(rec):
    d = rec["data"]; req = d["required"]; full = (1 << len(req)) - 1
    bit = lambda n: 1 << req.index(n) if n in req else 0
    pq = [(0, 0, -1, bit(0))]; seen = set()
    while pq:
        c, u, col, m = heapq.heappop(pq)
        if u == 17 and m == full: return c
        if (u, col, m) in seen: continue
        seen.add((u, col, m))
        for a, b, w, k in d["edges"]:
            if a == u and k != col: heapq.heappush(pq, (c + w, b, k, m | bit(b)))
