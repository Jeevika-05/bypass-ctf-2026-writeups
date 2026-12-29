# Sparse route alignment: suffix DP, then pick the smallest (i,j) that keeps the optimum
def solve(rec):
    d = rec["data"]; A, B, M = d["A"], d["B"], d["matrix"]; n, m, K = len(A), len(B), 9
    NEG = -10**9
    G = [[[0 if k == 0 else NEG] * (m + 3) for _ in range(n + 3)] for k in range(K + 1)]
    for k in range(1, K + 1):
        for i in range(n - 1, -1, -1):
            for j in range(m - 1, -1, -1):
                G[k][i][j] = max(G[k][i+1][j], G[k][i][j+1], M[A[i]][B[j]] + G[k-1][i+2][j+2])
    out = []; i = j = 0
    for k in range(K, 0, -1):
        target = G[k][i][j]
        a, b = next((a, b) for a in range(i, n) for b in range(j, m) if M[A[a]][B[b]] + G[k-1][a+2][b+2] == target)
        out.append([a, b]); i, j = a + 2, b + 2
    return [G[K][0][0], out]
