"""Solvers for record 3 puzzle types."""
import itertools
import json


def balanced_severance(header, files):
    d = json.loads(files["partition.json"])
    n, size = d["vertices"], d["left_size"]
    quotas = [(sum(1 << v for v in q["vertices"]), q["left_count"]) for q in d["quotas"]]
    best = None
    for rest in itertools.combinations(range(1, n), size - 1):
        left = (0,) + rest
        mask = sum(1 << v for v in left)
        if any(bin(mask & m).count("1") != c for m, c in quotas):
            continue
        cost = sum(w for u, v, w in d["edges"] if (mask >> u ^ mask >> v) & 1)
        if best is None or (cost, left) < best:
            best = (cost, left)
    return "%d|%s" % (best[0], ",".join(map(str, best[1])))


def sealed_cargo(header, files):
    d = json.loads(files["cargo.json"])
    w, cap = d["weights"], d["capacity"]
    n = len(w)
    bad = {frozenset(p) for p in d["incompatibilities"]}

    def search(bins):
        """Fill `bins` containers, each opened with the smallest unused item: lex order."""
        best = []

        def fill(used, packed):
            if best:
                return
            if len(used) == n:
                best.append(packed)
                return
            if len(packed) == bins:
                return
            if sum(w[i] for i in range(n) if i not in used) > cap * (bins - len(packed)):
                return
            first = min(i for i in range(n) if i not in used)
            others = [i for i in range(n) if i not in used and i != first]
            options = []

            def grow(group, load, start):
                options.append(group)
                for k in range(start, len(others)):
                    j = others[k]
                    if load + w[j] <= cap and all(frozenset((j, g)) not in bad for g in group):
                        grow(group + [j], load + w[j], k + 1)

            grow([first], w[first], 0)
            for group in sorted(options):
                fill(used | set(group), packed + [group])

        fill(set(), [])
        return best[0] if best else None

    for bins in range(1, n + 1):
        packed = search(bins)
        if packed:
            return "%d|%s" % (bins, ";".join(",".join(map(str, g)) for g in packed))


SOLVERS = {"Balanced Severance": balanced_severance, "Sealed Cargo": sealed_cargo}
