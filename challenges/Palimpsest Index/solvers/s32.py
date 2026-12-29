"""Solvers for record 32 puzzle types."""
import collections
import functools
import itertools
import json
from fractions import Fraction


def single_pass_itinerary(header, files):
    d = json.loads(files["itinerary.json"])
    costs = d["costs"]
    n = len(costs)
    pairs = d.get("precedence") or d["precedences"]
    need = [0] * n
    for a, b in pairs:
        need[b] |= 1 << a
    full, inf = (1 << n) - 1, float("inf")

    def moves(node, visited):
        for v in range(n):
            if visited >> v & 1 or costs[node][v] is None or need[v] & ~visited or (v == n - 1 and visited | 1 << v != full):
                continue
            yield costs[node][v] + togo(v, visited | 1 << v), v

    @functools.lru_cache(maxsize=None)
    def togo(node, visited):
        if visited == full:
            return 0 if node == n - 1 else inf
        return min((c for c, _ in moves(node, visited)), default=inf)

    assert not need[0]
    path, visited = [0], 1
    total = togo(0, 1)
    while visited != full:
        _, v = min(moves(path[-1], visited))
        path.append(v)
        visited |= 1 << v
    return "%d|%s" % (total, ",".join(map(str, path)))


def drifted_public_clocks(header, files):
    d = json.loads(files["observations.json"])
    channels = collections.defaultdict(list)
    for channel, ref, local in d["tie_points"]:
        channels[channel].append((ref, local))
    models = {}
    for channel, points in channels.items():
        best = (0, None)
        for (x1, y1), (x2, y2), (x3, y3) in itertools.combinations(points, 3):
            if len({x1, x2, x3}) < 3:
                continue
            a = (Fraction(y3 - y1, x3 - x1) - Fraction(y2 - y1, x2 - x1)) / (x3 - x2)
            b = Fraction(y2 - y1, x2 - x1) - a * (x1 + x2)
            c = y1 - a * x1 * x1 - b * x1
            if a <= 0 or any(v.denominator != 1 for v in (a, b, c)):
                continue
            good = sum(a * x * x + b * x + c == y for x, y in points)
            if good > best[0]:
                best = (good, (int(a), int(b), int(c)))
        assert best[0] > len(points) // 2, (channel, best[0])
        models[channel] = best[1]
    out = []
    for channel, local in d["targets"]:
        a, b, c = models[channel]
        hits = [x for x in range(100000) if a * x * x + b * x + c == local]
        assert len(hits) == 1, (channel, hits)
        out.append(str(hits[0]))
    return ",".join(out)


SOLVERS = {"Single-Pass Itinerary": single_pass_itinerary, "Drifted Public Clocks": drifted_public_clocks}
