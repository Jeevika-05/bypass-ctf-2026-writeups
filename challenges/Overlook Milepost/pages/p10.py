"""Note 10: exact bin packing with conflicts, lexicographically smallest solution."""


def solve(page):
    j = page["evidence"][0]["json"]
    W, C = j["weights"], j["capacity"]
    n = len(W)
    bad = [0]*n
    for a, b in j["incompatibilities"]:
        bad[a] |= 1 << b
        bad[b] |= 1 << a
    feasible = []
    for m in range(1, 1 << n):
        items = [i for i in range(n) if m >> i & 1]
        if sum(W[i] for i in items) <= C and not any(bad[i] & m for i in items):
            feasible.append((items, m))
    feasible.sort()   # lexicographic order of the container vectors
    memo = {0: 0}

    def need(rest):
        if rest not in memo:
            low = rest & -rest
            memo[rest] = 1 + min((need(rest & ~m) for _, m in feasible if m & low and not m & ~rest), default=99)
        return memo[rest]

    rest, out = (1 << n) - 1, []
    total = need(rest)
    while rest:
        low = rest & -rest
        for items, m in feasible:
            if m & low and not m & ~rest and need(rest & ~m) == need(rest) - 1:
                out.append(items)
                rest &= ~m
                break
    assert len(out) == total
    return "%d|%s" % (total, ";".join(",".join(map(str, c)) for c in out))
