"""Note 11: constrained minimum bisection by exhaustive search."""
from itertools import combinations


def solve(page):
    j = page["evidence"][0]["json"]
    n, k, E = j["vertices"], j["left_size"], j["edges"]
    groups = j["quotas"]
    parsed = []
    for g in groups:
        if isinstance(g, dict):
            members = g.get("vertices") or g.get("members")
            count = next(v for key, v in g.items() if key not in ("vertices", "members", "name", "id"))
        else:
            members, count = g
        parsed.append((sum(1 << v for v in members), count))
    best = []
    for rest in combinations(range(1, n), k-1):
        left = (0,) + rest
        m = sum(1 << v for v in left)
        if any(bin(m & g).count("1") != c for g, c in parsed):
            continue
        cost = sum(w for a, b, w in E if (m >> a & 1) != (m >> b & 1))
        if not best or (cost, left) < best[0]:
            best = [(cost, left)]
    cost, left = best[0]
    return "%d|%s" % (cost, ",".join(map(str, left)))
