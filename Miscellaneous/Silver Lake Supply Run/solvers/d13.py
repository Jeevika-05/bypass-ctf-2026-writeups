# Inventory ledger: direct simulation
def solve(rec):
    M = 1000000007; x = list(rec["data"]["initial"]); out = []
    for op in rec["data"]["operations"]:
        if op[0] == "affine":
            _, l, r, a, b = op
            for i in range(l, r): x[i] = (a * x[i] + b) % M
        else:
            _, l, r = op
            out.append([sum(x[l:r]) % M, sum(v * v for v in x[l:r]) % M])
    return out
