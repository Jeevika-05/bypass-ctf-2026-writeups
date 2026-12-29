# Damaged manifest alignment: edit distance with adjacent swap
def solve(rec):
    d = rec["data"]; A, B, c = d["source"], d["target"], d["costs"]; n, m = len(A), len(B)
    D = [[10**9] * (m + 1) for _ in range(n + 1)]; D[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            if i: D[i][j] = min(D[i][j], D[i-1][j] + c["delete"])
            if j: D[i][j] = min(D[i][j], D[i][j-1] + c["insert"])
            if i and j: D[i][j] = min(D[i][j], D[i-1][j-1] + (0 if A[i-1] == B[j-1] else c["replace"]))
            if i > 1 and j > 1 and A[i-2] == B[j-1] and A[i-1] == B[j-2]: D[i][j] = min(D[i][j], D[i-2][j-2] + c["swap"])
    return D[n][m]
