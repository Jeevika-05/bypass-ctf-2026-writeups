# Three relief depots: all vertex triples on the tree
from itertools import combinations
def solve(rec):
    d = rec["data"]; dem = d["demand"]; n = len(dem); INF = 10**9
    D = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for i, (p, w) in enumerate(zip(d["parent"], d["edge_lengths"]), 1): D[i][p] = D[p][i] = w
    for k in range(n):
        for i in range(n):
            for j in range(n): D[i][j] = min(D[i][j], D[i][k] + D[k][j])
    cost, S = min((sum(dem[v] * min(D[v][s] for s in S) for v in range(n)), list(S)) for S in combinations(range(n), 3))
    return [cost, S]
