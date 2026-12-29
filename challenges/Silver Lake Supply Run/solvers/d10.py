# Crate order: Dijkstra over permutations, ties by swap sequence
import heapq
def solve(rec):
    d = rec["data"]; pc = d["position_cost"]; P = d["penalty"]
    start = tuple(d["initial"]); goal = tuple(sorted(start)); pq = [(0, (), start)]; seen = set()
    while pq:
        c, seq, s = heapq.heappop(pq)
        if s == goal: return [c, list(seq)]
        if s in seen: continue
        seen.add(s)
        for i in range(len(s) - 1):
            t = list(s); t[i], t[i+1] = t[i+1], t[i]
            heapq.heappush(pq, (c + pc[i] + P[s[i]][s[i+1]], seq + (i,), tuple(t)))
