"""Note 17: integer point hit by the most forward rays."""
from collections import Counter
from itertools import combinations


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def on_ray(q, p, d):
    v = tuple(q[i]-p[i] for i in range(3))
    return cross(v, d) == (0, 0, 0) and dot(v, d) >= 0


def solve(page):
    rays = page["evidence"][0]["json"]["rays"]
    found = set()
    for (_, p, d), (_, q, e) in combinations(rays, 2):
        n = cross(d, e)
        nn = dot(n, n)
        w = tuple(q[i]-p[i] for i in range(3))
        if not nn or dot(w, n):
            continue
        t = dot(cross(w, e), n)
        hit = [p[i]*nn + d[i]*t for i in range(3)]
        if all(h % nn == 0 for h in hit):
            found.add(tuple(h//nn for h in hit))
    scored = Counter({pt: sum(on_ray(pt, p, d) for _, p, d in rays) for pt in found})
    (true, n), (_, m) = scored.most_common(2)
    assert n == 18 and m == 14, scored.most_common(3)
    bad = sorted(i for i, p, d in rays if not on_ray(true, p, d))
    return "%d,%d,%d|%s" % (true + (",".join(bad),))
