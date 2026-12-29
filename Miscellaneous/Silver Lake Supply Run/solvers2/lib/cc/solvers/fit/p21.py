"""L21: inverse Walsh-Hadamard transform of the spectrum gives (-1)^f(x)."""


def solve(puzzle):
    d = puzzle["data"]
    n, W = d["variables"], d["spectrum"]
    N = 1 << n
    f = []
    for x in range(N):
        g = sum(W[m] * (-1 if bin(x & m).count("1") & 1 else 1) for m in range(N))
        assert g in (N, -N), g
        f.append(0 if g == N else 1)
    return f
