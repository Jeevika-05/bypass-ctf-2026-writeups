# Inventory checksum windows: enumerate all windows
def solve(rec):
    d = rec["data"]; v = d["values"]; m = d["mouldus"] if "mouldus" in d else d["m"]; r = d["remainder"]
    W = [(j - i, i, j) for i in range(len(v)) for j in range(i + 1, len(v) + 1) if sum(v[i:j]) % m == r]
    length, i, j = min(W)
    return [len(W), length, i, j]
