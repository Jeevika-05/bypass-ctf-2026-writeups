# Packing-list corrections: edit-distance DP with pair and transpose ops, counting optimal paths
def solve(rec):
    A, B = rec["data"]["A"], rec["data"]["B"]; n, m = len(A), len(B)
    D = [[None] * (m + 1) for _ in range(n + 1)]; D[0][0] = (0, 1)
    for i in range(n + 1):
        for j in range(m + 1):
            if not i and not j: continue
            opts = []
            for di, dj, c in ((1, 0, 3), (0, 1, 3), (2, 0, 5), (0, 2, 5)):
                if i >= di and j >= dj: opts.append((di, dj, c))
            if i and j: opts.append((1, 1, 0 if A[i-1] == B[j-1] else 4))
            if i > 1 and j > 1 and A[i-2] != A[i-1] and A[i-2] == B[j-1] and A[i-1] == B[j-2]:
                opts.append((2, 2, 2))
            vals = [(D[i-a][j-b][0] + c, D[i-a][j-b][1]) for a, b, c in opts]
            best = min(v for v, _ in vals)
            D[i][j] = (best, sum(k for v, k in vals if v == best) % (10**9 + 7))
    return list(D[n][m])
