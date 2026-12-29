# Uncertain radio route: exact Gaussian elimination of (I - Q) x = cost
from fractions import Fraction as F
def solve(rec):
    W = rec["data"]["transition_weights"]; c = rec["data"]["step_cost"]; n = len(c)
    M = [[F(int(i == j)) - F(W[i][j], sum(W[i])) for j in range(n)] + [F(c[i])] for i in range(n)]
    for col in range(n):
        p = next(r for r in range(col, n) if M[r][col]); M[col], M[p] = M[p], M[col]
        M[col] = [x / M[col][col] for x in M[col]]
        for r in range(n):
            if r != col: M[r] = [a - M[r][col] * b for a, b in zip(M[r], M[col])]
    return [[M[i][n].numerator, M[i][n].denominator] for i in range(n)]
