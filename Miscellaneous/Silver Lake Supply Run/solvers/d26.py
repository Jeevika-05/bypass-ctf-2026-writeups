# Ration distribution: min-cost flow by successive shortest paths (Bellman-Ford)
def solve(rec):
    d = rec["data"]; n = d["nodes"]; E = []
    for u, v, c, w in d["arcs"]: E.append([u, v, c, w]); E.append([v, u, 0, -w])
    need = d["requested"]; total = 0
    while need:
        dist = [10**9] * n; dist[0] = 0; pe = [None] * n
        for _ in range(n):
            for i, (u, v, c, w) in enumerate(E):
                if c and dist[u] + w < dist[v]: dist[v] = dist[u] + w; pe[v] = i
        path = []; v = n - 1
        while v: path.append(pe[v]); v = E[pe[v]][0]
        f = min(need, min(E[i][2] for i in path))
        for i in path: E[i][2] -= f; E[i ^ 1][2] += f
        need -= f; total += f * dist[n - 1]
    return total
