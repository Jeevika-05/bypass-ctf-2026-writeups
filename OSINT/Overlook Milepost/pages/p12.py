"""Note 12: minimum-weight polygon triangulation (interval DP)."""


def solve(page):
    j = page["evidence"][0]["json"]
    n, W = j["vertices"], j["diagonal_cost"]
    best = {(i, i+1): (0, ()) for i in range(n-1)}

    def side(i, k):
        cost, diags = best[i, k]
        if k - i > 1 and not (i == 0 and k == n-1):
            return cost + W[i][k], diags + ((i, k),)
        return cost, diags

    for span in range(2, n):
        for i in range(n-span):
            k = i + span
            options = []
            for m in range(i+1, k):
                a, b = side(i, m), side(m, k)
                options.append((a[0] + b[0], tuple(sorted(a[1] + b[1]))))
            best[i, k] = min(options)
    cost, diags = best[0, n-1]
    assert len(diags) == n-3
    return "%d|%s" % (cost, ",".join("%d-%d" % d for d in diags))
