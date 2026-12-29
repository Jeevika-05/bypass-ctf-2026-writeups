"""L18: Boolean affine function parity(x&m)^b; brute-force m,b and require exactly 13 false rows."""


def solve(puzzle):
    rows = puzzle["data"]["rows"]
    hits = []
    for m in range(256):
        for b in (0, 1):
            wrong = sum((bin(x & m).count("1") & 1 ^ b) != y for x, y in rows)
            hits.append((wrong, m, b))
    hits.sort()
    assert hits[0][0] == 13 and hits[1][0] > 13, hits[:3]
    return [hits[0][1], hits[0][2]]
