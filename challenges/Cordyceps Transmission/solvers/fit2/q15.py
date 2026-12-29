"""Batch 15: polyform exact cover (backtracking, anchors) and coupled-sensor ghost model (RANSAC + permutation vote + gain/bias search)."""
import collections, itertools, random
from fractions import Fraction


def norm(cells):
    mx = min(c[0] for c in cells); my = min(c[1] for c in cells)
    return tuple(sorted((x - mx, y - my) for x, y in cells))


def orientations(cells):
    out = set()
    pts = [tuple(c) for c in cells]
    for refl in (False, True):
        for rot in range(4):
            q = pts
            if refl:
                q = [(-x, y) for x, y in q]
            for _ in range(rot):
                q = [(-y, x) for x, y in q]
            out.add(norm(q))
    return out


def foundry(case):
    j = case["observations"][0]["json"]
    W, H = j["width"], j["height"]
    free = {(x, y) for x in range(W) for y in range(H)} - {tuple(h) for h in j["holes"]}
    names = sorted(j["pieces"])
    assert sum(len(j["pieces"][n]) for n in names) == len(free), (sum(len(j["pieces"][n]) for n in names), len(free))
    anchor = {n: tuple(j["anchors"][n]) for n in names}
    owner = {a: n for n, a in anchor.items()}
    assert len(owner) == len(names)
    # placements per piece (must contain its anchor, must not cover another piece's anchor)
    plc = {}
    for n in names:
        ps = set()
        for o in orientations(j["pieces"][n]):
            for ax in range(W):
                for ay in range(H):
                    cells = frozenset((x + ax, y + ay) for x, y in o)
                    if cells <= free and anchor[n] in cells and all(owner.get(c, n) == n for c in cells):
                        ps.add(cells)
        plc[n] = list(ps)
    by_cell = collections.defaultdict(list)
    for n in names:
        for p in plc[n]:
            for c in p:
                by_cell[c].append((n, p))
    sols = []

    def dfs(covered, used, chosen):
        if len(sols) > 1:
            return
        if len(covered) == len(free):
            sols.append(dict(chosen))
            return
        cell = min((c for c in free if c not in covered), key=lambda c: len(by_cell[c]))
        for n, p in by_cell[cell]:
            if n in used or covered & p:
                continue
            chosen[n] = p
            dfs(covered | p, used | {n}, chosen)
            del chosen[n]
    dfs(frozenset(), frozenset(), {})
    assert len(sols) == 1, len(sols)
    s = sols[0]
    return "|".join("%s:%s" % (n, ",".join("%d.%d" % c for c in sorted(s[n], key=lambda c: (c[1], c[0])))) for n in names)


def solve_exact(rows, ys):
    n = len(rows[0])
    m = [[Fraction(v) for v in r] + [Fraction(y)] for r, y in zip(rows, ys)]
    for c in range(n):
        p = next((r for r in range(c, n) if m[r][c] != 0), None)
        if p is None:
            return None
        m[c], m[p] = m[p], m[c]
        inv = 1 / m[c][c]
        m[c] = [x * inv for x in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    sol = [m[i][n] for i in range(n)]
    if any(s.denominator != 1 or abs(s) > 27 for s in sol):
        return None
    return [int(s) for s in sol]


def ghost(case):
    cal, A, B = (o["json"] for o in case["observations"])
    # permutation by vote: sensor_b[k] == canonical[perm[k]]
    perm = []
    for k in range(8):
        votes = collections.Counter(jx for p in cal["feature_pairs"] for jx in range(8) if p["sensor_b"][k] == p["canonical"][jx])
        perm.append(votes.most_common(1)[0][0])
    assert sorted(perm) == list(range(8)), perm
    print("  permutation:", perm)
    # A: model candidates by RANSAC
    arows = [[1] + r["features"] for r in A["rows"]]
    ay = [r["reading"] for r in A["rows"]]
    fits = lambda c, rows, ys: [i for i in range(len(rows)) if sum(a * b for a, b in zip(c, rows[i])) == ys[i]]
    rng = random.Random(15)
    models = {}
    for _ in range(400000):
        idx = rng.sample(range(len(arows)), 9)
        c = solve_exact([arows[i] for i in idx], [ay[i] for i in idx])
        if c is None:
            continue
        f = fits(c, arows, ay)
        if len(f) >= 15:
            models[tuple(c)] = f
        if len(models) >= 2 and _ > 20000:
            break
    print("  A models:", {m: len(f) for m, f in models.items()})
    # gain/bias candidates from calibration (exactly gain_faults mismatches)
    q = cal["quantum"]
    gb = []
    for g in cal["gain_options"]:
        for b in range(cal["bias_bounds"][0], cal["bias_bounds"][1] + 1):
            bad = sum((g * r["level"] + b) // q * q != r["reading"] for r in cal["gain_calibration"])
            if bad == cal["gain_faults"]:
                gb.append((g, b))
    print("  gain/bias from calibration:", gb)
    good = []
    for c, fa in models.items():
        if len(A["rows"]) - len(fa) != A["bad_count"]:
            continue
        for g, b in gb:
            fb = []
            for i, r in enumerate(B["rows"]):
                can = [0] * 8
                for k in range(8):
                    can[perm[k]] = r["features"][k]
                m = c[0] + sum(a * x for a, x in zip(c[1:], can))
                if (g * m + b) // q * q == r["reading"]:
                    fb.append(i)
            if len(B["rows"]) - len(fb) == B["bad_count"]:
                good.append((c, g, b, fa, fb))
    assert len(good) == 1, len(good)
    c, g, b, fa, fb = good[0]
    rej = [A["rows"][i]["id"] for i in range(len(A["rows"])) if i not in set(fa)] + \
          [B["rows"][i]["id"] for i in range(len(B["rows"])) if i not in set(fb)]
    return "%s|%s|%d,%d|%s" % (",".join(map(str, c)), ",".join(map(str, perm)), g, b, ",".join(sorted(rej)))


SOLVERS = [foundry, ghost]
