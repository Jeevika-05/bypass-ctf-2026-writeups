# Dormant register: augmented 8x8 matrix exponentiation
def solve(rec):
    d = rec["data"]; p = d["p"]
    M = [row + [b] for row, b in zip(d["A"], d["b"])] + [[0] * 7 + [1]]
    def mul(X, Y): return [[sum(a * b for a, b in zip(r, c)) % p for c in zip(*Y)] for r in X]
    R = [[int(i == j) for j in range(8)] for i in range(8)]; n = d["steps"]
    while n:
        if n & 1: R = mul(R, M)
        M = mul(M, M); n >>= 1
    v = d["initial"] + [1]
    return [sum(a * b for a, b in zip(r, v)) % p for r in R[:7]]
