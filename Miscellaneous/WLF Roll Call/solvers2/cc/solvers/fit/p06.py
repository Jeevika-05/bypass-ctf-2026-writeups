"""L06: ROBDD width profile. Level k nodes = distinct cofactors (over the first k vars) that depend on variable k."""


def solve(puzzle):
    d = puzzle["data"]
    n, truth = d["variables"], d["truth"]
    assert len(truth) == 1 << n
    counts = []
    for k in range(n):
        size = 1 << (n - k)
        subs = {truth[i:i + size] for i in range(0, len(truth), size)}
        half = size // 2
        counts.append(len({s for s in subs if s[:half] != s[half:]}))
    return counts
