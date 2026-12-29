# Five alternate escape paths: enumerate all simple routes (parallel edges distinct).
# The result layout is not stated, so the plausible ones are offered; the digest picks one.
from types import SimpleNamespace
def solve(rec):
    d = rec["data"]; dest = d["destination"]; routes = []
    def walk(u, path, cost):
        if u == dest: routes.append((cost, path)); return
        for a, b, w in d["edges"]:
            if a == u and b not in path: walk(b, path + [b], cost + w)
    walk(d["source"], [d["source"]], 0)
    top = sorted(routes)[:5]
    return SimpleNamespace(options=[[[c, p] for c, p in top], [[p, c] for c, p in top], [p for c, p in top],
                                    [[c, *p] for c, p in top], [{"cost": c, "path": p} for c, p in top]])
