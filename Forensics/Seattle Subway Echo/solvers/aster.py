"""One solver per bulletin type, keyed by the <h2> title. Each takes (files, text) and returns the answer string.
files = {file name: parsed JSON} from the bulletin's application/json blocks."""
SOLVERS = {}

def solver(title):
    def add(f):
        SOLVERS[title] = f
        return f
    return add

@solver("Interference Spectrum")
def spectrum(files, text):
    d = files["spectrum-graph.json"]
    costs, n = d["costs"], len(d["costs"])
    nb = [[] for _ in range(n)]
    for a, b in d["edges"]:
        nb[a].append(b); nb[b].append(a)
    best = [10**9, None]
    col = [None]*n
    def dfs(v, total):
        rest = 0
        for u in range(v, n):                      # lower bound: cheapest still-legal channel
            used = {col[w] for w in nb[u] if w < v}
            free = [costs[u][c] for c in range(4) if c not in used]
            if not free: return
            rest += min(free)
        if total + rest >= best[0]: return
        if v == n:
            best[:] = [total, col[:]]; return
        for c in range(4):                          # ascending, so the first optimum is lexicographically smallest
            if all(col[w] != c for w in nb[v] if w < v):
                col[v] = c; dfs(v+1, total + costs[v][c]); col[v] = None
    dfs(0, 0)
    return f"{best[0]}|{''.join(map(str, best[1]))}"

@solver("State Bus")
def state_bus(files, text):
    d = files["observations.json"]
    back = {(s, o): (i, ns) for s, i, o, ns in d["probes"]}
    s, out = 0, []
    for o in d["target"]:
        i, s = back[s, o]; out.append(str(i))
    return "".join(out)

@solver("Mosaic of Salt: Damaged Tesserae")
def mosaic(files, text):
    import base64, numpy as np
    card = files["mural-card.json"]; N, T = card["size"], card["threshold"]
    ids, edges = [], []                                   # edges[tile][rot][side] = 22x3 pixels, clockwise
    for name, f in files.items():
        if not name.endswith(".ppm"): continue
        raw = base64.b64decode(f["base64"])
        parts = raw.split(None, 4)
        w, h = int(parts[1]), int(parts[2])
        img = np.frombuffer(raw[-w*h*3:], np.uint8).reshape(h, w, 3).astype(int)
        rots = []
        for k in range(4):
            a = np.rot90(img, -k)
            rots.append([a[0, 1:-1], a[1:-1, -1], a[-1, 1:-1][::-1], a[1:-1, 0][::-1]])
        ids.append(name.split("/")[-1][:-4]); edges.append(rots)
    E = np.array(edges)                                   # tile, rot, side, 22, 3
    n = len(ids)
    dark = (E <= 6).all((3, 4))                           # tile, rot, side
    flat = E.reshape(n*4*4, 22, 3); rev = flat[:, ::-1]
    D = np.abs(flat[:, None] - rev[None]).sum((2, 3)).reshape(n, 4, 4, n, 4, 4)
    ok = (D <= T) & ~dark[:, :, :, None, None, None] & ~dark[None, None, None]
    states = [(t, k) for t in range(n) for k in range(4)]
    def border_ok(cell, t, k):
        r, c = divmod(cell, N)
        return all(bool(dark[t, k, s]) == edge for s, edge in enumerate((r == 0, c == N-1, r == N-1, c == 0)))
    dom = {cell: {(t, k) for t, k in states if border_ok(cell, t, k)} for cell in range(N*N)}
    a = ids.index(card["anchor"]); dom[0] = {s for s in dom[0] if s[0] == a}
    H = ok[:, :, 1, :, :, 3]; V = ok[:, :, 2, :, :, 0]    # left-right and top-bottom compatibility
    M = {1: H.reshape(n*4, n*4), N: V.reshape(n*4, n*4)}
    M[-1], M[-N] = M[1].T, M[N].T
    vec = {}
    for c, d in dom.items():
        v = np.zeros(n*4, bool); v[[t*4+k for t, k in d]] = True; vec[c] = v
    def neigh(c):
        r, col = divmod(c, N)
        return [c+d for d, good in ((1, col < N-1), (-1, col > 0), (N, r < N-1), (-N, r > 0)) if good]
    def propagate(dom):
        changed = True
        while changed:
            changed = False
            for c in range(N*N):
                new = dom[c]
                for o in neigh(c):
                    new = new & M[c-o if abs(c-o) == N else c-o][dom[o]].any(0) if False else new & M[o-c][:, dom[o]].any(1)
                if new.sum() != dom[c].sum(): dom[c] = new; changed = True
            single = {c: dom[c].nonzero()[0][0]//4 for c in dom if len(set(dom[c].nonzero()[0]//4)) == 1}
            if len(set(single.values())) != len(single): return False
            for c in dom:
                for o, t in single.items():
                    if o != c and dom[c][t*4:t*4+4].any():
                        dom[c] = dom[c].copy(); dom[c][t*4:t*4+4] = False; changed = True
            if any(not dom[c].any() for c in dom): return False
        return True
    sols = []
    def search(dom):
        if len(sols) > 1 or not propagate(dom): return
        open_ = [c for c in dom if dom[c].sum() > 1]
        if not open_: sols.append(dom); return
        c = min(open_, key=lambda x: dom[x].sum())
        for s in dom[c].nonzero()[0]:
            d2 = dict(dom); v = np.zeros(n*4, bool); v[s] = True; d2[c] = v; search(d2)
    search(vec)
    assert len(sols) == 1, f"{len(sols)} solutions"
    out = [sols[0][c].nonzero()[0][0] for c in range(N*N)]
    return ",".join(f"{ids[s//4]}:{s%4}" for s in out)

def exact_cover(universe, rows, limit=2):
    """rows: {row key: set of items}. Returns up to `limit` lists of row keys covering every item once."""
    cover = {i: set() for i in universe}
    for k, items in rows.items():
        for i in items: cover[i].add(k)
    sols, chosen = [], []
    def go(cover):
        if not cover:
            sols.append(list(chosen)); return len(sols) >= limit
        item = min(cover, key=lambda i: len(cover[i]))
        for r in sorted(cover[item], key=repr):
            gone = set().union(*(cover[i] for i in rows[r]))
            sub = {i: s - gone for i, s in cover.items() if i not in rows[r]}
            chosen.append(r)
            if go(sub): return True
            chosen.pop()
        return False
    go(cover)
    return sols

@solver("Polyform Foundry")
def foundry(files, text):
    d = files["foundry.json"]; W, H = d["width"], d["height"]
    free = {(x, y) for x in range(W) for y in range(H)} - {tuple(h) for h in d["holes"]}
    rows = {}
    for pid, shape in d["pieces"].items():
        anchor = tuple(d["anchors"][pid])
        for flip in (1, -1):
            cells = [(flip*x, y) for x, y in shape]
            for _ in range(4):
                cells = [(-y, x) for x, y in cells]
                for ax, ay in cells:
                    placed = frozenset((x-ax+anchor[0], y-ay+anchor[1]) for x, y in cells)
                    if placed <= free:
                        rows[pid, tuple(sorted(placed, key=lambda c: (c[1], c[0])))] = placed | {pid}
    sols = exact_cover(free | set(d["pieces"]), rows)
    assert len(sols) == 1, f"{len(sols)} solutions"
    return "|".join(pid + ":" + ",".join(f"{x}.{y}" for x, y in cells) for pid, cells in sorted(sols[0]))

@solver("Rotated Bit Bus")
def bit_bus(files, text):
    d = files["observations.json"]; P = d["probes"]
    perm, mask = [], []
    for j in range(32):
        err, i, m = min((sum(((x >> i) ^ (y >> j) ^ m) & 1 for x, y in P), i, m) for i in range(32) for m in (0, 1))
        perm.append(i); mask.append(m)
    assert len(set(perm)) == 32
    out = b""
    for y in d["target"]:
        x = 0
        for j in range(32):
            x |= (((y >> j) ^ mask[j]) & 1) << perm[j]
        out += x.to_bytes(4, "little")
    return out.rstrip(b"\0").decode()

@solver("Drift Register")
def drift(files, text):
    d = files["clock-register.json"]; lo, hi = d["bias_bounds"]; plo, phi = d["step_period_bounds"]
    by = {}
    for c in d["calibration"]: by.setdefault(c["device"], []).append((c["reference"], c["raw"]))
    fit = {}
    for dev, pts in by.items():
        good = []
        for g in d["gain_options"]:
            for p in range(plo, phi+1):
                for b in {r - g*t - t//p for t, r in pts}:
                    if lo <= b <= hi and sum(g*t+b+t//p != r for t, r in pts) == d["bad_per_device"]:
                        good.append((g, b, p))
        assert len(set(good)) == 1, (dev, good)
        fit[dev] = good[0]
    times = []
    for e in d["events"]:
        g, b, p = fit[e["device"]]
        est = (e["raw"] - b) * p // (g*p + 1)
        ts = [t for t in range(est-4, est+5) if g*t+b+t//p == e["raw"]]
        assert len(ts) == 1, (e, ts)
        times.append((ts[0], e["id"]))
    assert len({t for t, _ in times}) == len(times)
    return ",".join(i for _, i in sorted(times)) + "|" + ";".join(f"{k}:{g},{b},{p}" for k, (g, b, p) in sorted(fit.items()))

@solver("Overlapping Export")
def overlap(files, text):
    d = files["observations.json"]; size = int(__import__("re").search(r"(\d+)-cell source", text).group(1))
    src = {}
    for start, rot, frag in d["records"]:
        orig = frag[-rot % len(frag):] + frag[:-rot % len(frag)] if rot % len(frag) else frag
        for i, v in enumerate(orig):
            assert src.setdefault((start+i) % size, v) == v, "overlap mismatch"
    return ",".join(str(src[i]) for i in d["indices"])

@solver("Fragmented Seating")
def seating(files, text):
    d = files["seating.json"]; names = d["names"]; n = len(names)
    def ok(c, a, b):
        k, v, dist = c["kind"], c["value"], abs(a-b)
        if k == "distance": return dist == v
        if k == "before": return (a < b) == bool(v) if v in (0, 1) and False else a < b
        if k == "parity": return dist % 2 == v
        if k == "gap": return dist >= v
        raise ValueError(k)
    sols, pos = [], {}
    def go():
        if len(sols) > 1: return
        if len(pos) == n:
            sols.append(sorted(names, key=pos.get)); return
        def options(x):
            return [s for s in range(n) if s not in pos.values() and all(
                ok(c, s if c["a"] == x else pos[c["a"]], s if c["b"] == x else pos[c["b"]])
                for c in d["constraints"] if x in (c["a"], c["b"]) and (c["b"] if c["a"] == x else c["a"]) in pos)]
        x, opts = min(((x, options(x)) for x in names if x not in pos), key=lambda t: len(t[1]))
        for s in opts:
            pos[x] = s; go(); del pos[x]
    go()
    assert len(sols) == 1, f"{len(sols)} solutions"
    return ",".join(sols[0])

@solver("Sable Grammar: Fractured Dialects")
def sable(files, text):
    d = files["parallel-corpus.json"]
    tense_of = {"ak": "past", "um": "present", "es": "future"}
    def split(u):
        ws = u.split()
        v = [w for w in ws if w[:2] not in ("qu", "za")]
        assert len(v) == 1, u
        return next(w for w in ws if w[:2] == "qu")[2:], next(w for w in ws if w[:2] == "za")[2:], v[0][:-2], v[0][-2:]
    nouns, verbs = {}, {}
    for e in d["examples"]:
        s, o, v, t = split(e["utterance"]); g = e["gloss"]
        assert tense_of[t] == g[5], e
        for store, key, val in ((nouns, s, (g[0], g[1])), (nouns, o, (g[3], g[4])), (verbs, v, g[2])):
            if key is None or val is None or "?" in (val if isinstance(val, tuple) else (val,)): continue
            assert store.setdefault(key, val) == val, (key, val, store[key])
    for body, (n, num) in list(nouns.items()):            # regular stems: stem+il (one), stem+vor (many)
        if body.endswith("il"): nouns.setdefault(body[:-2] + "vor", (n, "many"))
        if body.endswith("vor"): nouns.setdefault(body[:-3] + "il", (n, "one"))
    out = []
    for q in d["queries"]:
        s, o, v, t = split(q["utterance"] if isinstance(q, dict) else q)
        out.append("-".join([*nouns[s], verbs[v], *nouns[o], tense_of[t]]))
    return "|".join(out).lower()

@solver("Drifted Public Clocks")
def clocks(files, text):
    from itertools import combinations
    from fractions import Fraction as F
    d = files["observations.json"]; by = {}
    for ch, x, y in d["tie_points"]: by.setdefault(ch, []).append((x, y))
    fit = {}
    def quad(ch):
        pts, best = by[ch], (0, None)
        for (x1, y1), (x2, y2), (x3, y3) in combinations(pts, 3):
            if len({x1, x2, x3}) < 3: continue
            a = F(F(y3-y1, x3-x1) - F(y2-y1, x2-x1), x3-x2)
            b = F(y2-y1, x2-x1) - a*(x1+x2); c = y1 - a*x1*x1 - b*x1
            if a <= 0 or a.denominator != 1 or b.denominator != 1 or c.denominator != 1: continue
            a, b, c = int(a), int(b), int(c)
            n = sum(a*x*x+b*x+c == y for x, y in pts)
            if n > best[0]: best = (n, (a, b, c))
        assert best[0] >= 4, (ch, best, len(pts))
        return best[1]
    out = []
    for ch, local in d["targets"]:
        a, b, c = fit.setdefault(ch, quad(ch))
        ts = [t for t in range(100000) if a*t*t+b*t+c == local]
        assert len(ts) == 1, (ch, ts)
        out.append(ts[0])
    return ",".join(map(str, out))

@solver("Interaction Ghost")
def ghost(files, text):
    import itertools, random, numpy as np
    d = files["samples.json"]; rows = d["rows"]; B = d["bound"]; need = len(rows) - d["corrupt_rows"]
    X = np.array([r["features"] for r in rows]); y = np.array([r["output"] for r in rows])
    pairs = list(itertools.combinations(range(d["features"]), 2))
    designs = [np.column_stack([np.ones(len(rows)), X, X[:, i]*X[:, j]]) for i, j in pairs]
    rnd = random.Random(1)
    for trial in range(20000):
        for (i, j), M in zip(pairs, designs):
            idx = rnd.sample(range(len(rows)), M.shape[1])
            try: coef = np.linalg.solve(M[idx], y[idx])
            except np.linalg.LinAlgError: continue
            c = np.rint(coef)
            if np.abs(c-coef).max() > 1e-6 or np.abs(c).max() > B: continue
            good = np.isclose(M @ c, y)
            if good.sum() == need:
                bad = sorted(r["id"] for r, g in zip(rows, good) if not g)
                return f"{i},{j}|" + ",".join(str(int(v)) for v in c) + "|" + ",".join(bad)
    raise ValueError("no model")

@solver("Calibration Film")
def film(files, text):
    import base64, hashlib, re
    card = files["card.json"]; raw = base64.b64decode(files["film.ppm"]["base64"])
    w, h = card["width"], card["height"]; px = raw[-w*h*3:]
    proto = [(s, c["nibble"]) for c in card["calibration"] for s in c["samples"]]
    nib = []
    for r in range(h):
        row = [min(proto, key=lambda p: abs(p[0]-px[(r*w+c)*3]))[1] for c in range(w)]
        k = card["row_left_shifts"][r] % w
        nib += row[-k:] + row[:-k] if k else row
    data = bytes(a << 4 | b for a, b in zip(nib[::2], nib[1::2]))[:card["size"]]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    off = int(re.search(r"offset (\d+)", text).group(1)); n = int(re.search(r"the (\d+) ASCII bytes", text).group(1))
    return data[off:off+n].decode()

@solver("Single-Pass Itinerary")
def itinerary(files, text):
    from functools import lru_cache
    d = files["itinerary.json"]; C = d["costs"]; n = len(C); end = n-1
    need = [0]*n
    for a, b in d["precedence"]: need[b] |= 1 << a
    full = (1 << n) - 1
    @lru_cache(None)
    def go(mask, u):
        if mask == full: return (0, ()) if u == end else (float("inf"), ())
        best = (float("inf"), ())
        for v in range(n):
            if not mask >> v & 1 and C[u][v] is not None and need[v] & mask == need[v] and (v != end or mask | 1 << v == full):
                c, path = go(mask | 1 << v, v)
                best = min(best, (c + C[u][v], (v,) + path))
        return best
    assert need[0] == 0
    cost, path = go(1, 0)
    return f"{cost}|" + ",".join(map(str, (0,) + path))

@solver("Circular Bloom: Repeated Islands")
def bloom(files, text):
    import sys, collections
    d = files["short-reads.json"]; L, k, depth, anchor = d["length"], d["k"], d["nominal_depth"], d["anchor"]
    bridges = files["paired-reads.json"]["bridges"]
    rc = lambda s: s[::-1].translate(str.maketrans("ACGT", "TGCA"))
    canon = lambda s: min(s, rc(s))
    cnt = collections.Counter(canon(r) for r in d["reads"])
    mult = {kmer: int(c/depth + 0.5) for kmer, c in cnt.items() if int(c/depth + 0.5)}
    assert sum(mult.values()) == L, (sum(mult.values()), L)
    total, left = dict(mult), dict(mult)
    pairs = []                                            # (first window, second window, distance), either strand
    for b in bridges:
        dist = b["start_distance"]
        pairs.append([(b["left"], b["right"], dist), (rc(b["right"]), rc(b["left"]), dist)])
    force = collections.defaultdict(list)
    for alts in pairs:
        if total.get(canon(alts[0][0]), 0) == 1:
            for a, b, dist in alts: force[a].append((b, dist))
        if total.get(canon(alts[0][1]), 0) == 1:
            for a, b, dist in alts: force[b].append((a, -dist))
    want, sols, nodes = {}, set(), [0]
    seq = list(anchor)
    sys.setrecursionlimit(5000)
    def place(i, w):
        c = canon(w)
        if left.get(c, 0) == 0 or want.get(i % L, w) != w: return None
        new = []
        for other, dist in force.get(w, ()):
            j = (i + dist) % L
            if want.get(j, other) != other or (j <= i and "".join((seq + seq[:k])[j:j+k]) != other):
                for x in new: del want[x]
                return None
            if j not in want: want[j] = other; new.append(j)
        left[c] -= 1
        return c, new
    def undo(state):
        c, new = state; left[c] += 1
        for x in new: del want[x]
    def go(i):                                            # windows 0..i are placed
        nodes[0] += 1
        assert nodes[0] < 5_000_000, "search too large"
        if i == L-1:
            s = "".join(seq[:L])
            if "".join(seq[L:]) != anchor[:len(seq)-L]: return
            ring = s + s[:k]
            win = [ring[p:p+k] for p in range(L)]
            if collections.Counter(map(canon, win)) != collections.Counter(mult): return
            if all(any(win[p] == a and win[(p+dist) % L] == b for a, b, dist in alts for p in range(L)) for alts in pairs):
                sols.add(s)
            return
        tail = "".join(seq[-(k-1):])
        for base in "ACGT":
            if i+1 >= L-k+1 and base != anchor[(i+1+k-1) - L]: continue
            st = place(i+1, tail + base)
            if st:
                seq.append(base); go(i+1); seq.pop(); undo(st)
    st = place(0, anchor); assert st
    go(0)
    assert len(sols) == 1, f"{len(sols)} assemblies"
    return sols.pop()

@solver("Factory Interlock")
def job_shop(files, text):
    d = files["job-shop.json"]; J = d["jobs"]; M = d["machines"]; n = len(J)
    best = [10**9, None]
    seen = {}
    def go(idx, jr, mr, seq):
        mload = [0]*M
        lb = max(mr)
        for j in range(n):
            rem = 0
            for m, t in J[j][idx[j]:]:
                rem += t; mload[m] += t
            lb = max(lb, jr[j]+rem)
        lb = max(lb, max(mr[m]+mload[m] for m in range(M)))
        if lb >= best[0]: return
        if all(idx[j] == len(J[j]) for j in range(n)):
            best[:] = [lb, list(seq)]; return
        key = (tuple(idx), tuple(jr), tuple(mr))
        if key in seen: return                      # same state already explored from a lexicographically smaller prefix
        seen[key] = 1
        for j in range(n):
            if idx[j] < len(J[j]):
                m, t = J[j][idx[j]]
                end = max(jr[j], mr[m]) + t
                old = jr[j], mr[m]
                idx[j] += 1; jr[j] = mr[m] = end; seq.append(j)
                go(idx, jr, mr, seq)
                seq.pop(); idx[j] -= 1; jr[j], mr[m] = old
    go([0]*n, [0]*n, [0]*M, [])
    return f"{best[0]}|" + ",".join(map(str, best[1]))

def solve_mod(rows, p):
    """Gauss-Jordan over GF(p). rows = [a0..an-1, b]; returns the unique solution or None."""
    M = [[v % p for v in r] for r in rows]; n = len(M[0]) - 1; rank = 0
    for col in range(n):
        piv = next((r for r in range(rank, len(M)) if M[r][col]), None)
        if piv is None: return None
        M[rank], M[piv] = M[piv], M[rank]
        inv = pow(M[rank][col], -1, p); M[rank] = [v*inv % p for v in M[rank]]
        for r in range(len(M)):
            if r != rank and M[r][col]:
                f = M[r][col]; M[r] = [(a - f*b) % p for a, b in zip(M[r], M[rank])]
        rank += 1
    if any(M[r][n] for r in range(rank, len(M))): return None
    return [M[r][n] for r in range(n)]

def robust_mod(rows, p, false_rows, seed=1):
    """Solution of a GF(p) system in which exactly `false_rows` rows are wrong."""
    import random
    rnd = random.Random(seed); n = len(rows[0]) - 1
    for _ in range(200000):
        x = solve_mod(rnd.sample(rows, n), p)
        if x is not None and sum(sum(a*v for a, v in zip(r, x)) % p != r[n] % p for r in rows) == false_rows:
            return x
    raise ValueError("no solution")

def crt(residues, moduli):
    from math import prod
    N = prod(moduli)
    return sum(r * (N//m) * pow(N//m, -1, m) for r, m in zip(residues, moduli)) % N

@solver("Congruence Matrix")
def congruence(files, text):
    import re
    tables = files["observations.json"]["tables"]
    bad = 3
    sols = [robust_mod(t["rows"], t["p"], bad) for t in tables]
    return ",".join(str(crt([s[i] for s in sols], [t["p"] for t in tables])) for i in range(len(sols[0])))

@solver("Network Projection")
def network(files, text):
    import numpy as np
    from scipy.optimize import linprog
    d = files["network.json"]; nodes = d["nodes"]; n = len(nodes)
    cal = d["label_calibration"]
    perm = []
    for s in range(n):
        score = [sum(a[j] == b[s] for a, b in cal) for j in range(n)]
        j = max(range(n), key=score.__getitem__)
        assert score[j] >= len(cal)-2 and sorted(score)[-2] < len(cal)-2, (s, sorted(score)[-3:])
        perm.append(j)
    assert sorted(perm) == list(range(n))
    X = np.array([t["probe"] for t in d["probe_tests"]], float); m = len(X)
    Y = np.array([t["measured"] for t in d["probe_tests"]], float)
    adj = np.zeros((n, n), int)
    for s, v in enumerate(perm):                      # L1 decoding: min sum of residuals with 0 <= edge <= 1
        cost = np.r_[np.zeros(n), np.ones(m)]
        A = np.block([[X, -np.eye(m)], [-X, -np.eye(m)]]); b = np.r_[Y[:, s], -Y[:, s]]
        bounds = [(0, 1)]*n + [(0, None)]*m
        bounds[v] = (0, 0)
        res = linprog(cost, A_ub=A, b_ub=b, bounds=bounds, method="highs")
        row = np.rint(res.x[:n]).astype(int)
        assert np.abs(res.x[:n]-row).max() < 1e-6
        wrong = int((np.abs(X @ row - Y[:, s]) > 0.5).sum())
        assert wrong <= d["max_corrupt_per_channel"], (s, wrong)
        adj[v] = row
    assert (adj == adj.T).all()
    edges = sorted(f"{nodes[i]}>{nodes[j]}" for i in range(n) for j in range(i+1, n) if adj[i, j])
    return ",".join(edges) + "|" + ",".join(map(str, perm))

@solver("Signed Road Register")
def road(files, text):
    import random
    d = files["observations.json"]; C = d["constraints"]; rnd = random.Random(1)
    names = sorted({x for a, b, _ in C for x in (a, b)})
    bad = 6
    for _ in range(100000):
        pos = {names[0]: 0}; order = C[:]; rnd.shuffle(order)
        grew = True
        while grew:                                   # random spanning tree
            grew = False
            for a, b, o in order:
                if a in pos and b not in pos: pos[b] = pos[a]+o; grew = True
                elif b in pos and a not in pos: pos[a] = pos[b]-o; grew = True
        if sum(pos[b]-pos[a] != o for a, b, o in C) <= bad:
            for sign in (1, -1):
                ans = ",".join(sorted(names, key=lambda k: sign*pos[k]))
                if __import__("hashlib").sha256(ans.encode()).hexdigest() == d["answer_sha256"]:
                    return ans
            raise ValueError("hash mismatch for both directions")
    raise ValueError("no consistent layout")

@solver("Matching Vault")
def vault(files, text):
    from collections import Counter
    L = files["left-register.json"]["records"]; R = files["right-register.json"]; cal = R["calibration"]
    n = len(cal[0][0]); axes = []
    for k in range(n):
        (j, sg, off), hits = max(((( j, sg, off), c) for j in range(n) for sg in (1, -1)
                                  for off, c in Counter(b[k]-sg*a[j] for a, b in cal).items()), key=lambda t: t[1])
        assert hits >= len(cal) - R["calibration_faults"], hits
        axes.append((j, sg, off))
    assert len({a[0] for a in axes}) == n
    out = []
    for l in L:
        img = [sg*l["signature"][j]+off for j, sg, off in axes]
        m = [r["id"] for r in R["records"] if sum(a == b for a, b in zip(img, r["signature"])) >= n-1]
        assert len(m) == 1, (l["id"], m)
        out.append((l["id"], m[0]))
    assert len({b for _, b in out}) == len(out)
    return ",".join(f"{a}:{b}" for a, b in sorted(out))

@solver("Column Cipher")
def column(files, text):
    import hashlib, base64
    d = files["observations.json"]; size = int(7); A = d["alphabet"]
    blocks = [(p[i:i+size], c[i:i+size]) for p, c in d["probes"] for i in range(0, len(p), size)]
    perm, sub = [], {}
    for i in range(size):
        ok = []
        for j in range(size):
            m = {}
            if all(m.setdefault(p[j], c[i]) == c[i] for p, c in blocks) and len(set(m.values())) == len(m): ok.append((j, m))
        assert len(ok) == 1, (i, len(ok))
        perm.append(ok[0][0]); sub.update(ok[0][1])
    inv = {v: k for k, v in sub.items()}
    plain = ""
    for b in range(0, len(d["target"]), size):
        blk = [None]*size
        for i, j in enumerate(perm): blk[j] = inv[d["target"][b+i]]
        plain += "".join(blk)
    plain = plain[:d["length"]]
    bits = "".join(f"{A.index(ch):05b}" for ch in plain)
    cands = [plain, bytes(int(bits[i:i+8], 2) for i in range(0, len(bits)//8*8, 8)).decode("latin1")]
    for c in cands:
        if hashlib.sha256(c.encode()).hexdigest() == d["answer_sha256"]: return c
    raise ValueError(f"hash mismatch {cands}")

@solver("Sequence Alignment")
def align(files, text):
    d = files["alignment.json"]; a, b = d["first"], d["second"]; S, dl, ins = d["substitution"], d["deletion"], d["insertion"]
    n, m = len(a), len(b); G = [[0]*(m+1) for _ in range(n+1)]; step = [[""]*(m+1) for _ in range(n+1)]
    for i in range(n, -1, -1):
        for j in range(m, -1, -1):
            if i == n and j == m: continue
            opts = []
            if i < n: opts.append((dl[a[i]] + G[i+1][j], "D"))
            if j < m: opts.append((ins[b[j]] + G[i][j+1], "I"))
            if i < n and j < m: opts.append((S[a[i]][b[j]] + G[i+1][j+1], "M"))
            G[i][j], step[i][j] = min(opts)
    i = j = 0; ops = ""
    while i < n or j < m:
        o = step[i][j]; ops += o; i += o != "I"; j += o != "D"
    return f"{G[0][0]}|{ops}"

@solver("Adjacent Powers")
def powers(files, text):
    d = files["observations.json"]
    p = {u: v for _, u, v in d["probes"]}
    assert len(p) == len(d["probes"])
    back = {v: u for u, v in p.items()}
    return ",".join(str(back[y]) for y in d["target"])

@solver("Coupled Placement")
def placement(files, text):
    d = files["placement.json"]; D, P, W = d["distance"], d["placement"], d["interaction"]; n = len(P)
    order = sorted(range(n), key=lambda i: -sum(W[i]))
    best = [10**12, []]
    site = {}
    def extra(i, s):                                   # cost added by putting instrument i on site s
        return P[i][s] + sum(W[i][j]*D[s][t] for j, t in site.items())
    def go(k, cost, free):
        if k == n:
            if cost < best[0]: best[:] = [cost, [dict(site)]]
            elif cost == best[0]: best[1].append(dict(site))
            return
        bound = cost
        for i in order[k:]:
            opts = [extra(i, s) for s in free if P[i][s] is not None]
            if not opts: return
            bound += min(opts)
        if bound > best[0]: return
        i = order[k]
        for c, s in sorted((extra(i, s), s) for s in free if P[i][s] is not None):
            site[i] = s; go(k+1, cost+c, free - {s}); del site[i]
    go(0, 0, frozenset(range(n)))
    assert len(best[1]) == 1, "optimum not unique"
    return ",".join(str(best[1][0][i]) for i in range(n)) + f"|{best[0]}"

@solver("Projective Alphabet")
def projective(files, text):
    import itertools, hashlib
    d = files["observations.json"]; p = d["p"]; INF = p; P = d["probes"]
    def apply(m, x):
        a, b, c, e = m
        num, den = (a, c) if x == INF else ((a*x+b) % p, (c*x+e) % p)
        return INF if den % p == 0 else num * pow(den, -1, p) % p
    finite = [(x, y) for x, y in P if x != INF and y != INF]
    for trio in itertools.combinations(finite, 3):
        M = [[x, 1, -x*y % p, -y % p] for x, y in trio]
        def det3(r): return (r[0][0]*(r[1][1]*r[2][2]-r[1][2]*r[2][1]) - r[0][1]*(r[1][0]*r[2][2]-r[1][2]*r[2][0])
                             + r[0][2]*(r[1][0]*r[2][1]-r[1][1]*r[2][0]))
        m = [(-1)**k * det3([[v for j, v in enumerate(row) if j != k] for row in M]) % p for k in range(4)]
        if (m[0]*m[3]-m[1]*m[2]) % p == 0: continue
        if sum(apply(m, x) != y for x, y in P) <= 9: break
    else:
        raise ValueError("no map")
    inv = {apply(m, x): x for x in range(p+1)}
    s = bytes(inv[y] for y in d["target"]).decode()
    assert hashlib.sha256(s.encode()).hexdigest() == d["answer_sha256"]
    return s

@solver("Stripe Morgue")
def stripes(files, text):
    import base64, zlib
    card = files["rack-card.json"]; p = card["field"]; k = card["degree"]+1; e = card["corrupt_per_group"]
    tl, cols = card["classification_tag_bytes"], card["value_columns"]
    groups = {}
    for name, f in files.items():
        if not name.endswith(".bin"): continue
        raw = base64.b64decode(f["base64"])
        ys = [int.from_bytes(raw[tl+1+2*i:tl+3+2*i], "big") for i in range(cols)]
        groups.setdefault(raw[:tl], []).append((raw[tl], ys, name.split("/")[-1][:-4]))
    chunks, bad = {}, []
    for tag, shards in groups.items():
        rows = [[0]*cols for _ in range(k)]; wrong_ids = None
        for c in range(cols):                                   # Berlekamp-Welch: Q(x) = y E(x), E monic degree e
            eqs = []
            for x, ys, _ in shards:
                y = ys[c]
                eqs.append([pow(x, i, p) for i in range(k+e)] + [-y*pow(x, i, p) % p for i in range(e)] + [y*pow(x, e, p) % p])
            sol = solve_mod(eqs, p); assert sol, (tag, len(shards))
            Q, E = sol[:k+e], sol[k+e:] + [1]
            coef = [0]*k
            for i in range(len(Q)-1, e-1, -1):
                f = Q[i]; coef[i-e] = f
                for j in range(e+1): Q[i-e+j] = (Q[i-e+j] - f*E[j]) % p
            assert not any(Q[:e])
            wrong = {sid for x, ys, sid in shards if sum(v*pow(x, i, p) for i, v in enumerate(coef)) % p != ys[c]}
            assert len(wrong) == e and wrong_ids in (None, wrong); wrong_ids = wrong
            for i in range(k): rows[i][c] = coef[i]
        bad += sorted(wrong_ids)
        frame = bytes(v for row in rows for v in row)
        idx, ln = frame[0], frame[1]
        body = frame[:2+ln]
        assert zlib.crc32(body) == int.from_bytes(frame[2+ln:6+ln], "big") and not any(frame[6+ln:])
        chunks[idx] = frame[2:2+ln].decode()
    assert sorted(chunks) == list(range(len(chunks)))
    return "".join(chunks[i] for i in sorted(chunks)) + "|" + ",".join(sorted(bad))

@solver("Serpentine Film")
def serpentine(files, text):
    import hashlib, base64
    d = files["observations.json"]; A = d["alphabet"]; grid = []
    for y, pix, mask in sorted(d["rows"]):
        row = [v ^ mask ^ 17 for v in pix]
        grid += row[::-1] if y % 2 else row
    s = "".join(A[grid[i] % len(A)] for i in d["indices"])
    cands = [s]
    try: cands.append(base64.b32decode(s + "="*(-len(s) % 8)).decode("latin1"))
    except Exception: pass
    for c in cands:
        if hashlib.sha256(c.encode()).hexdigest() == d["answer_sha256"]: return c
    raise ValueError(f"hash mismatch {cands}")

@solver("Last Logbook: Anonymous Media")
def logbook(files, text):
    import hashlib, collections
    H = files["headers.json"]; offs = {}
    for med in ("amber", "obsidian"):
        (off, c), = collections.Counter(x["raw"]-x["trusted"] for x in H["clock_calibration"] if x["medium"] == med).most_common(1)
        assert c == 12; offs[med] = off
    frags = {m: collections.defaultdict(list) for m in offs}
    for m in offs:
        for f in files[m+".json"]["fragments"]: frags[m][f["raw_time"]-offs[m]].append(f["fragment"])
    valid = {}
    for h in H["headers"]:
        near = {m: [f for d in range(-2, 3) for f in frags[m].get(h["time"]+d, [])] for m in offs}
        for a in near["amber"]:
            for b in near["obsidian"]:
                s = f"{h['id']}|{h['sequence']}|{h['time']}|{a+b}|{h['parent']}"
                if hashlib.sha256(s.encode()).hexdigest() == h["digest"]: valid[h["digest"]] = (h, a+b)
    chain, cur = [], H["terminal"]
    while cur != H["genesis"]:
        h, payload = valid[cur]; chain.append((h, payload)); cur = h["parent"]
    chain.reverse()
    assert [h["sequence"] for h, _ in chain] == list(range(H["records"]))
    return ",".join(h["id"] for h, _ in chain) + "|" + hashlib.sha256("".join(p for _, p in chain).encode()).hexdigest()

@solver("Unwritten Parities")
def parities(files, text):
    import zlib
    d = files["parity-card.json"]; n = d["width"]**2
    rows = [[sum(1 << c for c in q["cells"]), q["parity"]] for q in d["parities"]]
    rows += [[1 << int(i), v] for i, v in d["known"].items()]
    piv = {}
    for mask, bit in rows:
        for col, (m, b) in piv.items():
            if mask >> col & 1: mask ^= m; bit ^= b
        if not mask:
            assert bit == 0; continue
        col = mask.bit_length()-1
        for c, (m, b) in list(piv.items()):
            if m >> col & 1: piv[c] = (m ^ mask, b ^ bit)
        piv[col] = (mask, bit)
    assert len(piv) == n, f"rank {len(piv)} of {n}"
    s = "".join(str(piv[i][1]) for i in range(n))
    assert zlib.crc32(s.encode()) == d["checksum"]
    return s

def berlekamp_welch(points, p, ncoef, errors):
    """Coefficients (constant first) of the degree < ncoef polynomial through points with at most `errors` wrong."""
    for e in range(errors, -1, -1):
        eqs = [[pow(x, i, p) for i in range(ncoef+e)] + [-y*pow(x, i, p) % p for i in range(e)] + [y*pow(x, e, p) % p]
               for x, y in points]
        sol = solve_mod(eqs, p)
        if sol is None: continue
        Q, E = sol[:ncoef+e], sol[ncoef+e:] + [1]
        coef = [0]*ncoef
        for i in range(len(Q)-1, e-1, -1):
            f = Q[i]; coef[i-e] = f
            for j in range(e+1): Q[i-e+j] = (Q[i-e+j] - f*E[j]) % p
        if not any(Q[:e]): return coef
    raise ValueError("decoding failed")

@solver("Threefold Budget")
def budget(files, text):
    import numpy as np
    d = files["budgets.json"]; items = sorted(d["items"], key=lambda i: i["id"]); n = len(items)
    masks = np.arange(1 << n, dtype=np.int64)
    tot = np.zeros((4, 1 << n), np.int32)
    for i, it in enumerate(items):
        bit = ((masks >> i) & 1).astype(np.int32)
        for k, v in enumerate(it["costs"] + [it["value"]]): tot[k] += bit*v
    ok = np.logical_and.reduce([tot[k] <= b for k, b in enumerate(d["budgets"])])
    best = int(tot[3][ok].max())
    lists = [[items[i]["id"] for i in range(n) if m >> i & 1] for m in np.nonzero(ok & (tot[3] == best))[0].tolist()]
    return f"{best}|" + ",".join(min(lists))

@solver("Split Codeword")
def split_code(files, text):
    d = files["observations.json"]; p = d["p"]; deg = 9
    pts = [(x, (y - pow(x, deg, p)) % p) for x, y in d["observations"]]
    coef = berlekamp_welch(pts, p, deg, 5) + [1]
    roots = [x for x in range(p) if sum(c*pow(x, i, p) for i, c in enumerate(coef)) % p == 0]
    assert len(roots) == deg
    return ",".join(map(str, roots))

@solver("Subset Transcript")
def subset(files, text):
    d = files["observations.json"]; w = d["weights"]; n = len(w); K = 15
    def half(lo, hi):
        out = [(0, 0, 0, ())]                         # sum, cubes, count, indices
        for i in range(lo, hi):
            out += [(s+w[i], c+(i+1)**3, k+1, idx+(i,)) for s, c, k, idx in out]
        return out
    left = {}
    for s, c, k, idx in half(0, n//2): left.setdefault((s, c, k), []).append(idx)
    sols = [a + idx for s, c, k, idx in half(n//2, n) for a in left.get((d["sum"]-s, d["check"]-c, K-k), [])]
    assert len(sols) == 1, len(sols)
    return ",".join(map(str, sorted(sols[0])))

def edit_distance(a, b):
    prev = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j]+1, cur[-1]+1, prev[j-1] + (x != y)))
        prev = cur
    return prev[-1]

@solver("Scarred Inscription")
def inscription(files, text):
    import zlib
    d = files["inscriptions.json"]; A = d["alphabet"]; L = d["original_length"]
    out = []
    for rec in sorted(d["records"], key=lambda r: r["index"]):
        copies = rec["copies"]; crc = rec.get("crc32")
        score = lambda s: sum(min(edit_distance(s, c), 6)**2 for c in copies)
        def moves(s):
            for i in range(L):
                for ch in A:
                    if ch != s[i]: yield s[:i] + ch + s[i+1:]
            for i in range(L):
                t = s[:i] + s[i+1:]
                for j in range(L):
                    for ch in set("".join(c[max(j-1, 0):j+2] for c in copies)):
                        yield t[:j] + ch + t[j:]
        found = None
        for start in copies:
            s = (start + A[0]*L)[:L]; best = score(s)
            while found is None:
                for t in moves(s):
                    v = score(t)
                    if v < best: s, best = t, v; break
                else: break
            if zlib.crc32(s.encode()) == int(crc) and all(edit_distance(s, c) <= 2 for c in copies):
                found = s; break
        assert found, ("no reconstruction", rec["index"])
        out.append(found)
    return "".join(out)

@solver("Prism Matrix")
def prism(files, text):
    import random, zlib
    cal = files["calibration.json"]; cap = files["capture.json"]; p = cal["modulus"]; L = cal["channel_labels"]
    perm = []
    for s in range(6):
        score = [sum(r["canonical"][j] == r["exported"][s] for r in L) for j in range(6)]
        j = max(range(6), key=score.__getitem__); assert score[j] >= len(L)-cal["label_faults"]; perm.append(j)
    assert sorted(perm) == list(range(6))
    def unperm(v):
        out = [None]*6
        for s, j in enumerate(perm): out[j] = v[s]
        return out
    S = [(q["id"], q["stimulus"], unperm(q["exported"])) for q in cal["samples"]]
    rnd = random.Random(1)
    for _ in range(100000):
        pick = rnd.sample(S, 7); rows = []
        for r in range(6):
            sol = solve_mod([x+[1, y[r]] for _, x, y in pick], p)
            if sol is None: break
            rows.append(sol)
        if len(rows) < 6: continue
        bad = [i for i, x, y in S if any((sum(a*v for a, v in zip(m, x))+m[6]) % p != y[r] for r, m in enumerate(rows))]
        if len(bad) == cal["sample_faults"]: break
    else:
        raise ValueError("no map")
    inv_cols = [solve_mod([m[:6] + [int(r == c)] for r, m in enumerate(rows)], p) for c in range(6)]
    prev, plain = cap["initial_feedback"], ""
    for block in cap["blocks"]:
        y = unperm(block)
        z = [(y[r]-rows[r][6]) % p for r in range(6)]
        mixed = [sum(inv_cols[c][i]*z[c] for c in range(6)) % p for i in range(6)]
        plain += "".join(cap["alphabet"][(mixed[i]-prev[i]) % p] for i in range(6))
        prev = y
    for n in range(len(plain), 0, -1):
        if zlib.crc32(plain[:n].encode()) == cap["crc32"]:
            return plain[:n] + "|" + ",".join(sorted(bad))
    raise ValueError("crc mismatch " + plain)

@solver("Sealed Cargo")
def cargo(files, text):
    from functools import lru_cache
    d = files["cargo.json"]; w, cap = d["weights"], d["capacity"]; n = len(w)
    clash = [0]*n
    for a, b in d["incompatibilities"]: clash[a] |= 1 << b; clash[b] |= 1 << a
    fits = []
    for m in range(1, 1 << n):
        idx = [i for i in range(n) if m >> i & 1]
        if sum(w[i] for i in idx) <= cap and not any(clash[i] & m for i in idx): fits.append((idx, m))
    by_low = {}
    for idx, m in sorted(fits): by_low.setdefault(idx[0], []).append((idx, m))
    @lru_cache(None)
    def need(rest):
        if not rest: return 0
        low = (rest & -rest).bit_length()-1
        return 1 + min(need(rest ^ m) for _, m in by_low[low] if m & rest == m)
    rest, out, total = (1 << n)-1, [], need((1 << n)-1)
    while rest:
        low = (rest & -rest).bit_length()-1
        for idx, m in by_low[low]:
            if m & rest == m and need(rest ^ m) == need(rest)-1:
                out.append(idx); rest ^= m; break
    return f"{total}|" + ";".join(",".join(map(str, c)) for c in out)

@solver("Circular Multiplication")
def circular(files, text):
    import hashlib
    d = files["observations.json"]; p = d["p"]; n = len(d["probes"][0][0])
    rows = [[x[(i-j) % n] for j in range(n)] + [y[i]] for x, y in d["probes"] for i in range(n)]
    k = solve_mod(rows, p)
    assert k, "kernel not determined"
    out = []
    for c in d["target"]:
        out += solve_mod([[k[(i-j) % n] for j in range(n)] + [c[i]] for i in range(n)], p)
    s = bytes(out).rstrip(b"\0").decode()
    assert hashlib.sha256(s.encode()).hexdigest() == d["answer_sha256"]
    return s

@solver("Archive of Echoes: Broken Directory")
def echoes(files, text):
    import base64, zlib, struct, hashlib
    card = files["directory-card.json"]; blocks = []
    for name, f in files.items():
        if not name.endswith(".bin"): continue
        raw = base64.b64decode(f["base64"])
        for rev in "AB":
            if rev == "A": tag, ordn, ln, crc = struct.unpack("<BBHI", raw[:8])
            else: crc, ordn, tag, ln = struct.unpack(">IBBH", raw[:8])
            if len(raw) != 8+ln or ln % 2: continue
            data = bytes(b ^ ((tag ^ (ordn*29)) & 255) for b in raw[8:])
            out = bytearray()
            for a, b in zip(data[::2], data[1::2]):
                count, value = (a, b) if rev == "A" else (b, a)
                if not count: break
                out += bytes([value])*count
            else:
                prev = 0
                for i, v in enumerate(out): prev ^= v; out[i] = prev
                if zlib.crc32(out) == crc: blocks.append((tag, ordn, crc, bytes(out)))
    index = {}
    for tag, ordn, crc, data in blocks: index.setdefault((tag, ordn), {})[crc, data] = None
    found = []
    def go(i, tag, chain):
        if i == card["blocks"]:
            if chain[-1][0] == card["terminal_crc32"]:
                whole = b"".join(d for _, d in chain)
                if hashlib.sha256(whole).hexdigest() == card["archive_sha256"]: found.append(whole)
            return
        for crc, data in index.get((tag, i % 8), {}):
            if not found: go(i+1, crc & 255, chain + [(crc, data)])
    go(0, 0, [])
    return found[0].decode()

@solver("Copper Ledger: Split Settlement")
def ledger(files, text):
    import collections
    bal, clr, mer = files["balances.json"], files["clearing.json"], files["merchant.json"]
    off = {}
    for t in {r["terminal"] for r in clr["clock_calibration"]}:
        (o, c), = collections.Counter(r["raw"]-r["trusted"] for r in clr["clock_calibration"] if r["terminal"] == t).most_common(1)
        assert c >= 5; off[t] = o
    def dedupe(rows):
        out = {}
        for r in rows: assert out.setdefault(r["id"], r) == r, r
        return list(out.values())
    pay, cred, ref = dedupe(mer["events"]), dedupe(clr["credits"]), dedupe(mer["refunds"])
    rates = clr["rates"]
    conv = lambda rate, amt: (2*rates[rate][0]*amt + rates[rate][1]) // (2*rates[rate][1])
    groups = collections.defaultdict(lambda: ([], []))
    for p in pay: groups[p["terminal"], p["auth"], p["rate"], conv(p["rate"], p["minor"])][0].append(p)
    for c in cred: groups[c["terminal"], c["auth"], c["rate"], c["settled_minor"]][1].append((c["raw_time"]-off[c["terminal"]], c))
    match = {}
    for ps, cs in groups.values():
        cs.sort(key=lambda t: t[0]); j = 0
        for p in sorted(ps, key=lambda p: p["time"]):
            while cs[j][0] < p["time"]: j += 1
            assert cs[j][0] - p["time"] in (0, 1), (p, cs[j])
            match[p["id"]] = cs[j][1]; j += 1
    close = collections.Counter(bal["opening"])
    byid = {p["id"]: p for p in pay}
    for p in pay:
        close[p["source"]] -= p["minor"]; close[match[p["id"]]["destination"]] += match[p["id"]]["settled_minor"]
    for r in ref:
        p = byid[r["payment"]]
        close[p["source"]] += r["minor"]; close[match[p["id"]]["destination"]] -= conv(p["rate"], r["minor"])
    diff = [(a, v-close[a]) for a, v in sorted(bal["reported_close"].items()) if v != close[a]]
    assert len(diff) == 11, (len(diff), diff[:20])
    return ",".join(f"{a}:{v}" for a, v in diff)

@solver("Trajectory Forge")
def trajectory(files, text):
    d = files["tracks.json"]; frames = sorted(d["frames"], key=lambda f: f["tick"])
    x0, y0 = d["anchored_position"]; vl, vh = d["velocity_bounds"]; al, ah = d["acceleration_bounds"]
    sets = [(f["tick"], {tuple(q) for q in f["points"]}) for f in frames]
    V, A = range(vl, vh+1), range(al, ah+1)
    sols = []
    last_t, last = sets[-1]
    for vx in V:
        for ax in A:
            for vy in V:
                for ay in A:
                    path = []
                    for t, pts in sets:
                        q = (x0+vx*t+ax*t*(t-1)//2, y0+vy*t+ay*t*(t-1)//2)
                        if q not in pts: break
                        path.append(q)
                    else:
                        sols.append(((x0, y0, vx, vy, ax, ay), path))
    assert len(sols) == 1, len(sols)
    par, path = sols[0]
    return ",".join(map(str, par)) + "|" + ";".join(f"{x},{y}" for x, y in path)

def checked(files, candidates):
    """Return the candidate matching the bulletin's answer_sha256 (first candidate if it has none)."""
    import hashlib
    want = next((v["answer_sha256"] for v in files.values() if isinstance(v, dict) and "answer_sha256" in v), None)
    for c in candidates:
        if want is None or hashlib.sha256(c.encode()).hexdigest() == want: return c
    raise ValueError(f"hash mismatch: {[c[:200] for c in candidates]}")

@solver("Numbered Shares")
def shares(files, text):
    d = files["observations.json"]; p = d["p"]
    where = {((x*x+17*x+9) % p, (x**3+3*x) % p): x for x in range(1, 101)}
    pts = [(where[u, v], y) for u, v, y in d["shares"]]
    return checked(files, [",".join(map(str, berlekamp_welch(pts, p, 12, 9)))])

@solver("Relative Datum")
def datum(files, text):
    import itertools, collections, random
    ctl, rng = files["relative-control.json"], files["beacon-ranges.json"]
    ties, need = ctl["ties"], ctl["genuine_per_pair"]
    trans = [(perm, sg, s) for perm in itertools.permutations(range(3))
             for sg in itertools.product((1, -1), repeat=3) for s in ctl["scales"]]
    turn = lambda tr, v: tuple(tr[1][i]*tr[2]*v[tr[0][i]] for i in range(3))
    def apply(T, v):
        tr, off = T; return tuple(a+b for a, b in zip(turn(tr, v), off))
    known = {ctl["global_frame"]: (((0, 1, 2), (1, 1, 1), 1), (0, 0, 0))}
    while len(known) < len(ctl["frames"]):
        before = len(known)
        for f in ctl["frames"]:
            if f in known: continue
            links = [(apply(known[t[o]], t[o+"_local"]), t[m+"_local"]) for t in ties
                     for m, o in (("a", "b"), ("b", "a")) if t[m] == f and t[o] in known]
            if not links: continue
            best = (0, None)
            for tr in trans:
                (off, c), = collections.Counter(tuple(g[i]-turn(tr, l)[i] for i in range(3)) for g, l in links).most_common(1)
                if c > best[0]: best = (c, (tr, off))
            if best[0] >= need: known[f] = best[1]
        assert len(known) > before, known
    bad_ties = sorted(t["id"] for t in ties if apply(known[t["a"]], t["a_local"]) != apply(known[t["b"]], t["b_local"]))
    st = [(r["id"], apply(known[r["frame"]], r["local"]), r["squared_range"]) for r in rng["stations"]]
    lo, hi = rng["bounds"]; rnd = random.Random(1)
    q = 1000003
    for _ in range(100000):
        a, *rest = rnd.sample(st, 4)
        rows = [[2*(b[1][i]-a[1][i]) for i in range(3)] + [a[2]-b[2] + sum(v*v for v in b[1]) - sum(v*v for v in a[1])] for b in rest]
        sol = solve_mod(rows, q)
        if sol is None: continue
        P = [v if v < q//2 else v-q for v in sol]
        if not all(lo <= v <= hi for v in P): continue
        good = [sum((P[i]-g[i])**2 for i in range(3)) == r for _, g, r in st]
        if sum(good) == rng["genuine_ranges"]: break
    else:
        raise ValueError("no beacon")
    # "damaged" range records = every reading that does not describe the true beacon (15 decoy + 3 altered)
    damaged = sorted(s[0] for s, g in zip(st, good) if not g)
    return ",".join(map(str, P)) + "|" + ",".join(bad_ties) + "|" + ",".join(damaged)

@solver("Residue Mirror")
def mirror(files, text):
    import itertools
    rows = files["observations.json"]["rows"]; choices = []
    for p, s, q, a, b, t2, t3 in rows:
        c = [v for v in range(p) if (v*v - s*v + q) % p == 0 and (a*v*v + b*v) % p == t2 and (v**3+3*v+5) % p == t3]
        assert c, (p, "no root")
        choices.append(c)
    mods = [r[0] for r in rows]
    cands = {n for combo in itertools.product(*choices) if (n := crt(combo, mods)) < 2**105}
    return checked(files, [str(n) for n in cands])

@solver("Erased Stripes")
def erased(files, text):
    import base64, zlib, hashlib, re
    card = files["card.json"]; k, bs = card["data_lanes"], card["block_bytes"]; got = {}
    for name, f in files.items():
        if not name.endswith(".bin"): continue
        raw = base64.b64decode(f["base64"])
        if len(raw) == 3+bs+4 and zlib.crc32(raw[:-4]) == int.from_bytes(raw[-4:], "big"):
            got[int.from_bytes(raw[:2], "big"), raw[2]] = raw[3:-4]
    data = b""
    for st in range(card["stripes"]):
        lanes = [got.get((st, i)) for i in range(k+1)]
        missing = [i for i, v in enumerate(lanes) if v is None]
        assert len(missing) <= 1, (st, missing)
        if missing:
            x = bytes(bs)
            for v in lanes:
                if v is not None: x = bytes(a ^ b for a, b in zip(x, v))
            lanes[missing[0]] = x
        data += b"".join(lanes[:k])
    data = data[:card["size"]]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    off = int(re.search(r"offset (\d+)", text).group(1)); n = int(re.search(r"the (\d+) ASCII bytes", text).group(1))
    return data[off:off+n].decode()

@solver("Projection Calc")
def projcalc(files, text):
    from ortools.sat.python import cp_model
    d = files["projection.json"]; W, H = d["width"], d["height"]; M = d["measurements"]
    m = cp_model.CpModel()
    x = [m.new_int_var(0, d["max_cell"], f"x{i}") for i in range(W*H)]
    for r in range(H): m.add(sum(x[r*W:(r+1)*W]) == d["row_totals"][r])
    for c in range(W): m.add(sum(x[c::W]) == d["column_totals"][c])
    ok = [m.new_bool_var(q["id"]) for q in M]
    for q, b in zip(M, ok):
        m.add(sum(k*v for k, v in zip(q["mask"], x) if k) == q["reading"]).only_enforce_if(b)
    m.add(sum(ok) >= len(M) - d["faults"])
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = 300
    assert s.solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    g = [s.value(v) for v in x]
    bad = sorted(q["id"] for q in M if sum(k*v for k, v in zip(q["mask"], g)) != q["reading"])
    assert len(bad) == d["faults"]
    return checked(files, ["".join(map(str, g)) + "|" + ",".join(bad)])

@solver("Weighted Syntax")
def syntax(files, text):
    d = files["parse.json"]; T = d["terminals"]; n = len(T); best = {}
    leaf = d["leaf_costs"]
    for i, t in enumerate(T):
        best[i, i+1] = {nt: (leaf[nt][t], f"{nt}({t})") for nt in d["symbols"]}
    for length in range(2, n+1):
        for i in range(n-length+1):
            cell = {}
            for k in range(i+1, i+length):
                L, R = best[i, k], best[k, i+length]
                for parent, l, r, c in d["rules"]:
                    cand = (L[l][0] + R[r][0] + c, f"{parent}({L[l][1]},{R[r][1]})")
                    if parent not in cell or cand < cell[parent]: cell[parent] = cand
            best[i, i+length] = cell
    cost, tree = best[0, n][d["root"]]
    return checked(files, [f"{cost}|{tree}"])

def excerpt(data, card, text):
    """Verify the reconstructed archive and return the ASCII slice the bulletin asks for."""
    import hashlib, re
    data = data[:card["size"]]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"], "archive digest mismatch"
    off = int(re.search(r"offset (\d+)", text).group(1)); n = int(re.search(r"the (\d+) ASCII bytes", text).group(1))
    return data[off:off+n].decode()

@solver("Differential Stream")
def diffstream(files, text):
    import base64, zlib, struct, hashlib
    card = files["card.json"]; index = {}
    for name, f in files.items():
        if not name.endswith(".dat"): continue
        raw = base64.b64decode(f["base64"])
        seq, parent, ln, crc = struct.unpack(">HIHI", raw[:12])
        if len(raw) != 12+ln: continue
        key = (parent ^ (seq*41)) & 255; prev = 0; out = bytearray()
        for b in raw[12:]:
            prev = b ^ prev ^ key; out.append(prev)
        if zlib.crc32(out) == crc: index.setdefault((seq, parent), {})[crc, bytes(out)] = None
    first = min(s for s, _ in index)
    def go(seq, parent, data):
        if parent == card["terminal_crc"] and hashlib.sha256(data[:card["size"]]).hexdigest() == card["archive_sha256"]:
            return data
        for crc, out in index.get((seq, parent), {}):
            found = go(seq+1, crc, data+out)
            if found: return found
    return excerpt(go(first, 0, b""), card, text)

@solver("Transposed Bitplanes")
def bitplanes(files, text):
    import base64, struct
    card = files["card.json"]; S = card["samples"]
    perm, pol = [], []
    for j in range(8):
        err, i, m = min((sum(((a >> i) ^ (b >> j) ^ m) & 1 for a, b in S), i, m) for i in range(8) for m in (0, 1))
        perm.append(i); pol.append(m)
    assert len(set(perm)) == 8
    planes = []
    for k in range(card["planes"]):
        raw = base64.b64decode(files[f"planes/{k}.rle"]["base64"]); bits = []
        for bit, n in struct.iter_unpack("<BI", raw): bits += [bit]*n
        planes.append(bits)
    out = []
    for n in range(card["size"]):
        v = 0
        for j in range(8):
            v |= (planes[j][n] ^ pol[j]) << perm[j]
        out.append(v)
    return excerpt(bytes(out), card, text)

@solver("Meridian Ash: Broken Datum")
def meridian_ash(files, text):
    import itertools, collections, random
    ctl, sur = files["control-points.json"], files["surveys.json"]; T = {}
    def turn(tr, v):
        perm, sg, s = tr; return tuple(sg[i]*s*v[perm[i]] for i in range(2))
    def apply(f, v):
        tr, off = T[f]; return tuple(a+b for a, b in zip(turn(tr, v), off))
    for f in sorted({t["frame"] for t in ctl["ties"]}):
        best = (0, None)
        for tr in itertools.product(itertools.permutations(range(2)), itertools.product((1, -1), repeat=2), ctl["scales"]):
            (off, c), = collections.Counter(tuple(t["global"][i]-turn(tr, t["local"])[i] for i in range(2))
                                            for t in ctl["ties"] if t["frame"] == f).most_common(1)
            if c > best[0]: best = (c, (tr, off))
        assert best[0] == ctl["valid_per_frame"], (f, best)
        T[f] = best[1]
    bad_ties = sorted(t["id"] for t in ctl["ties"] if apply(t["frame"], t["local"]) != tuple(t["global"]))
    st = [(r["id"], apply(r["frame"], r["local"]), r["square_range"]) for r in sur["stations"]]
    lim, q, rnd = sur["limit"], 1000003, random.Random(1)
    for _ in range(100000):
        a, b, c = rnd.sample(st, 3)
        rows = [[2*(o[1][i]-a[1][i]) for i in range(2)] + [a[2]-o[2] + sum(v*v for v in o[1]) - sum(v*v for v in a[1])] for o in (b, c)]
        sol = solve_mod(rows, q)
        if sol is None: continue
        P = [v if v < q//2 else v-q for v in sol]
        if not all(-lim <= v <= lim for v in P): continue
        good = [sum((P[i]-g[i])**2 for i in range(2)) == r for _, g, r in st]
        if sum(good) == sur["valid_ranges"]: break
    else:
        raise ValueError("no beacon")
    bad = sorted(s[0] for s, g in zip(st, good) if not g)      # decoy-cluster readings count as corrupted too
    return checked(files, [f"{P[0]},{P[1]}|" + ",".join(bad_ties) + "|" + ",".join(bad)])

@solver("Latent Channel")
def latent(files, text):
    d = files["automaton.json"]; names = d["states"]; T, E, obs = d["transition_cost"], d["emission_cost"], d["observations"]
    n, m = len(names), len(obs); INF = float("inf")
    idx = lambda v: names.index(v) if isinstance(v, str) else v
    start, end = idx(d["start"]), idx(d["terminal"])
    togo = [[INF]*n for _ in range(m)]; nxt = [[None]*n for _ in range(m)]
    togo[m-1][end] = 0
    for t in range(m-2, -1, -1):
        for i in range(n):
            togo[t][i], nxt[t][i] = min((T[i][j] + E[j][obs[t+1]] + togo[t+1][j], j) for j in range(n))
    cost, s = min((T[start][j] + E[j][obs[0]] + togo[0][j], j) for j in range(n))
    path = [s]
    for t in range(m-1): path.append(nxt[t][path[-1]])
    return checked(files, [f"{cost}|" + "".join(names[i] for i in path)])

@solver("Mutual Preference")
def stable(files, text):
    import itertools
    d = files["preferences.json"]; L, R, C = d["left_preferences"], d["right_preferences"], d["costs"]; n = len(L)
    lr = [{r: i for i, r in enumerate(p)} for p in L]; rr = [{l: i for i, l in enumerate(p)} for p in R]
    best = None
    for perm in itertools.permutations(range(n)):              # permutations come in lexicographic order
        cost = sum(C[l][r] for l, r in enumerate(perm))
        if best and cost >= best[0]: continue
        inv = {r: l for l, r in enumerate(perm)}
        if any(rr[r][l] < rr[r][inv[r]] for l in range(n) for r in L[l][:lr[l][perm[l]]]): continue
        best = (cost, perm)
    return checked(files, [f"{best[0]}|" + ",".join(map(str, best[1]))])

@solver("Perspective Survey")
def perspective(files, text):
    from fractions import Fraction as F
    import random
    d = files["observations.json"]; pts = [(x, y, F(u), F(v)) for x, y, u, v in d["control"]]
    u0, v0 = map(F, d["photograph"]); rnd = random.Random(1)
    def solve(M):
        M = [[F(v) for v in r] for r in M]; n = len(M)
        for c in range(n):
            piv = next((r for r in range(c, n) if M[r][c]), None)
            if piv is None: return None
            M[c], M[piv] = M[piv], M[c]; M[c] = [v/M[c][c] for v in M[c]]
            for r in range(n):
                if r != c and M[r][c]: M[r] = [a - M[r][c]*b for a, b in zip(M[r], M[c])]
        return [r[n] for r in M]
    def project(h, x, y):
        den = h[6]*x + h[7]*y + 101
        return None if den == 0 else ((h[0]*x+h[1]*y+h[2])/den, (h[3]*x+h[4]*y+h[5])/den)
    for _ in range(5000):
        rows = []
        for x, y, u, v in rnd.sample(pts, 4):
            rows.append([x, y, 1, 0, 0, 0, -u*x, -u*y, 101*u]); rows.append([0, 0, 0, x, y, 1, -v*x, -v*y, 101*v])
        h = solve(rows)
        if h and sum(project(h, x, y) != (u, v) for x, y, u, v in pts) <= 5: break
    else:
        raise ValueError("no homography")
    hits = [f"{x},{y}" for x in range(1, 12) for y in range(1, 12) if project(h, x, y) == (u0, v0)]
    return checked(files, hits)

@solver("Phase Mesh")
def phase_mesh(files, text):
    import collections
    d = files["phase-mesh.json"]; p = d["modulus"]; a0, v0 = d["anchor"]; E = d["readings"]
    ph = {a0: v0}
    for _ in range(30):
        votes = collections.defaultdict(collections.Counter)
        for e in E:
            if e["a"] in ph: votes[e["b"]][(ph[e["a"]] + e["delta"]) % p] += 1
            if e["b"] in ph: votes[e["a"]][(ph[e["b"]] - e["delta"]) % p] += 1
        new = {n: c.most_common(1)[0][0] for n, c in votes.items()}; new[a0] = v0
        if new == ph: break
        ph = new
    bad = sorted(e["id"] for e in E if (ph[e["b"]] - ph[e["a"]] - e["delta"]) % p)
    assert len(bad) == d["faults"], len(bad)
    return checked(files, [",".join(str(ph[n]) for n in d["nodes"]) + "|" + ",".join(bad)])

@solver("Root Register")
def roots(files, text):
    import numpy as np
    d = files["observations.json"]; p = d["p"]; x = np.arange(p, dtype=np.int64); v = np.zeros(p, np.int64)
    for c in d["coefficients"][::-1]: v = (v*x + c) % p
    return checked(files, [",".join(map(str, np.nonzero(v == 0)[0].tolist()))])

@solver("Twofold Inventory")
def inventory(files, text):
    import itertools
    d = files["inventory.json"]
    by = {c: [i for i in d["items"] if i["class"] == c] for c in range(len(d["class_counts"]))}
    def half(classes):
        out = [(0, 0, [])]
        for c in classes:
            picks = [(sum(i["mass"] for i in s), sum(i["flux"] for i in s), [i["id"] for i in s])
                     for s in itertools.combinations(by[c], d["class_counts"][c])]
            out = [(m+pm, f+pf, ids+pid) for m, f, ids in out for pm, pf, pid in picks]
        return out
    order = sorted(by, key=lambda c: -len(by[c]))
    left = {(m, f): ids for m, f, ids in half(order[::2])}
    sols = [left[k] + ids for m, f, ids in half(order[1::2]) if (k := (d["total_mass"]-m, d["total_flux"]-f)) in left]
    assert len(sols) == 1, len(sols)
    return checked(files, [",".join(sorted(sols[0]))])

@solver("Cipher Cages")
def cages(files, text):
    from ortools.sat.python import cp_model
    d = files["cages.json"]; n = d["size"]; m = cp_model.CpModel()
    x = [m.new_int_var(1, n, f"x{i}") for i in range(n*n)]
    for i in range(n): m.add_all_different(x[i*n:(i+1)*n]); m.add_all_different(x[i::n])
    for c in d["cages"]: m.add(sum(x[i] for i in c["cells"]) == c["sum"])
    for i, v in d["givens"]: m.add(x[i] == v)
    s = cp_model.CpSolver(); assert s.solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    return checked(files, ["".join(str(s.value(v)) for v in x)])

@solver("Cold Constellation: Twin Plates")
def constellation(files, text):
    import itertools, numpy as np
    from scipy.spatial import cKDTree
    cat, plate = files["catalog.json"]["stars"], files["plate.json"]
    ids = [s[0] for s in cat]; Z = np.array([x + 1j*y for _, x, y in cat])
    D = np.array([x + 1j*y for x, y in plate["detected_stars"]]); FD = np.array([x + 1j*y for x, y in plate["fiducials"]])
    cand = [ids.index(i) for i in plate["possible_fiducial_ids"]]
    lo, hi = plate["scale_bounds"]; tol = plate["matching_tolerance"]; need = plate["genuine_stars"]
    for mirror in (False, True):
        C = np.conj(Z) if mirror else Z
        for a0, a1 in itertools.combinations(range(5), 2):
            for s0, s1 in itertools.permutations(cand, 2):
                a = (FD[a1]-FD[a0]) / (C[s1]-C[s0])
                if not lo <= abs(a) <= hi: continue
                b = FD[a0] - a*C[s0]
                pred = a*C[cand] + b
                if (np.abs(pred[:, None] - FD[None]).min(0) > 2*tol).any(): continue
                for _ in range(3):                        # least-squares refit on all current matches
                    P = a*C + b; tree = cKDTree(np.c_[P.real, P.imag])
                    obs = np.r_[FD, D]; dist, j = tree.query(np.c_[obs.real, obs.imag])
                    good = dist <= tol
                    if good.sum() < 10: break
                    A = np.c_[C[j[good]], np.ones(good.sum())]
                    a, b = np.linalg.lstsq(A, obs[good], rcond=None)[0]
                P = a*C + b; tree = cKDTree(np.c_[P.real, P.imag])
                dist, j = tree.query(np.c_[obs.real, obs.imag]); good = dist <= tol
                if good[:5].all() and good[5:].sum() == need:
                    stars = sorted(ids[k] for k in j[5:][good[5:]]); fid = sorted(ids[k] for k in j[:5])
                    return checked(files, [",".join(stars) + "|" + ",".join(fid)])
    raise ValueError("no fit")

@solver("Anonymous Scans")
def scans(files, text):
    import itertools, collections
    d = files["clouds.json"]; G = [tuple(p) for p in d["global"]]; out = []
    for sc in sorted(d["scans"], key=lambda s: s["id"]):
        hits = []
        for perm in itertools.permutations(range(3)):
            for sg in itertools.product((1, -1), repeat=3):
                cnt = collections.Counter(tuple(g[i] - sg[i]*l[perm[i]] for i in range(3)) for l in sc["points"] for g in G)
                off, c = cnt.most_common(1)[0]
                if c >= d["matching_points"]: hits.append(list(perm) + list(sg) + list(off))
        assert len(hits) == 1, (sc["id"], len(hits))
        out.append(sc["id"] + ":" + ",".join(map(str, hits[0])))
    return checked(files, [";".join(out)])

@solver("Lane Permutation")
def lanes(files, text):
    import base64, collections
    card = files["card.json"]; W = card["width"]
    cal = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in card["calibration"]]
    cols = [None]*W
    for s in range(W):
        (j, mask), c = max((((j, m), c) for j in range(W) for m, c in collections.Counter(a[j] ^ b[s] for a, b in cal).most_common(1)),
                           key=lambda t: t[1])
        assert c >= len(cal)-card["faults"]
        cols[j] = bytes(v ^ mask for v in base64.b64decode(files[f"lanes/{s}.bin"]["base64"]))
    data = bytes(v for word in zip(*cols) for v in word)
    return excerpt(data, card, text)

@solver("Mixed Radix")
def mixed(files, text):
    d = files["observations.json"]; B = d["bases"]; n = len(B)
    def digits(v):
        out = []
        for b in B: v, r = divmod(v, b); out.append(r)
        return out
    probes = [(digits(v), e) for v, e in d["probes"]]
    perm = []
    for s in range(n):
        ok = [j for j in range(n) if all(a[j] == e[s] for a, e in probes)]
        assert len(ok) == 1; perm.append(ok[0])
    dg = [0]*n
    for s, j in enumerate(perm): dg[j] = d["target"][s]
    v = 0
    for b, x in zip(B[::-1], dg[::-1]): v = v*b + x
    return checked(files, [str(v)])

@solver("Reordered Alphabet")
def alphabet(files, text):
    import base64, zlib
    card = files["card.json"]; recs = files["records.json"]; table = {}
    for ex in card["examples"]:
        std = base64.b32encode(bytes.fromhex(ex["raw"])).decode().rstrip("=")
        assert len(std) == len(ex["encoded"])
        for a, b in zip(ex["encoded"], std): assert table.setdefault(a, b) == b
    keep = {}
    for r in recs:
        if zlib.crc32(r["content"].encode()) == r["crc32"]: assert keep.setdefault(r["order"], r["content"]) == r["content"]
    assert sorted(keep) == list(range(len(keep)))
    s = "".join(table[c] for k in sorted(keep) for c in keep[k])
    return excerpt(base64.b32decode(s + "="*(-len(s) % 8)), card, text)

@solver("Reservoir Relay")
def relay(files, text):
    import networkx as nx
    d = files["reservoir.json"]; n = d["nodes"]
    g = nx.MultiDiGraph()
    g.add_node(0, demand=-d["demand"]); g.add_node(n-1, demand=d["demand"])
    for pid, u, v, cap, cost in d["edges"]: g.add_edge(u, v, key=pid, capacity=cap, weight=cost)
    cost, flow = nx.network_simplex(g)
    used = sorted((pid, f) for u in flow for v in flow[u] for pid, f in flow[u][v].items() if f)
    return checked(files, [f"{cost}|" + ",".join(f"{a}:{b}" for a, b in used)])

@solver("Ghost Instrument: Coupled Sensors")
def ghost_sensors(files, text):
    import collections, random, numpy as np
    cal, A, B = files["calibration.json"], files["instrument-a.json"], files["instrument-b.json"]
    pairs, n = cal["feature_pairs"], 8
    perm = []
    for i in range(n):
        score = [sum(p["canonical"][j] == p["sensor_b"][i] for p in pairs) for j in range(n)]
        j = max(range(n), key=score.__getitem__); assert score[j] >= len(pairs)-cal["feature_pair_faults"]; perm.append(j)
    assert sorted(perm) == list(range(n))
    q = cal["quantum"]; G = cal["gain_calibration"]; lo, hi = cal["bias_bounds"]
    gb = [(g, b) for g in cal["gain_options"] for b in range(lo, hi+1)
          if sum((g*r["level"]+b)//q*q != r["reading"] for r in G) == cal["gain_faults"]]
    assert len(gb) == 1, gb
    gain, bias = gb[0]
    XA = np.array([[1]+r["features"] for r in A["rows"]]); yA = np.array([r["reading"] for r in A["rows"]])
    XB = np.ones((len(B["rows"]), 9), int)
    for k, r in enumerate(B["rows"]):
        for i, j in enumerate(perm): XB[k, 1+j] = r["features"][i]
    yB = np.array([r["reading"] for r in B["rows"]])
    need_a, need_b = len(yA)-A["bad_count"], len(yB)-B["bad_count"]
    rnd = random.Random(1); tried = set()
    for _ in range(3_000_000):
        idx = rnd.sample(range(len(yA)), 9)
        try: sol = np.linalg.solve(XA[idx], yA[idx])
        except np.linalg.LinAlgError: continue
        c = np.rint(sol).astype(int)
        if np.abs(sol-c).max() > 1e-6 or np.abs(c).max() > 27 or tuple(c) in tried: continue
        tried.add(tuple(c))
        ga = XA @ c == yA
        gbm = (gain*(XB @ c)+bias)//q*q == yB
        if ga.sum() == need_a and gbm.sum() == need_b:
            bad = sorted([r["id"] for r, g in zip(A["rows"], ga) if not g] + [r["id"] for r, g in zip(B["rows"], gbm) if not g])
            return checked(files, [",".join(map(str, c.tolist())) + "|" + ",".join(map(str, perm)) + f"|{gain},{bias}|" + ",".join(bad)])
    raise ValueError("no genuine model")

@solver("Affine Transport")
def transport(files, text):
    import base64
    card = files["card.json"]; S = card["calibration"]
    err, a, b = min((sum((a*x+b) % 256 != y for x, y in S), a, b) for a in range(1, 256, 2) for b in range(256))
    assert err == card["faults"], err
    enc = base64.b64decode(files["capture.bin"]["base64"]); inv = pow(a, -1, 256)
    prev, out = card["initial_feedback"], []
    for c in enc:
        out.append(((c-b)*inv % 256) ^ prev); prev = c
    return excerpt(bytes(out), card, text)

@solver("Hidden Dendrite")
def dendrite(files, text):
    import collections
    d = files["echo-ranges.json"]; votes = collections.defaultdict(collections.Counter)
    for a, b, h in d["replicates"]: votes[frozenset((a, b))][h] += 1
    height = {}
    for k, c in votes.items():
        (h, n), = c.most_common(1); assert n >= 5; height[k] = h
    parent = {x: x for x in d["leaves"]}; members = {x: [x] for x in d["leaves"]}
    def find(x):
        while parent[x] != x: x = parent[x]
        return x
    merges = []
    for h in sorted(set(height.values())):
        pairs = [tuple(k) for k, v in height.items() if v == h]
        roots = {find(x) for pr in pairs for x in pr}
        assert len(roots) == 2, (h, roots)
        a, b = sorted(roots)
        assert len(pairs) == len(members[a])*len(members[b])
        parent[b] = a; members[a] += members.pop(b)
        merges.append(f"{h}:" + ",".join(sorted(members[a])))
    assert len(merges) == len(d["leaves"])-1
    return checked(files, [";".join(merges)])

@solver("Balanced Severance")
def severance(files, text):
    import itertools
    d = files["partition.json"]; n, k = d["vertices"], d["left_size"]; best = None
    quotas = [(sum(1 << v for v in q["vertices"]), q["left_count"]) for q in d["quotas"]]
    for rest in itertools.combinations(range(1, n), k-1):   # lexicographic order, vertex 0 always left
        left = (0,) + rest; m = sum(1 << v for v in left)
        if any((m & qm).bit_count() != c for qm, c in quotas): continue
        cut = sum(w for a, b, w in d["edges"] if (m >> a ^ m >> b) & 1)
        if best is None or cut < best[0]: best = (cut, left)
    return checked(files, [f"{best[0]}|" + ",".join(map(str, best[1]))])

def voucher_route(net, edges, ordered=True):
    """Cheapest (cost, arrival, node path, voucher edge) route. edges = (id,u,v,toll,dur,energy,risk,color,period,phase,span)."""
    import heapq, collections
    nodes = net["nodes"]; start, goal = nodes[0], nodes[-1]; cp = net["checkpoints"]
    colors = {e[7] for e in edges}; allmask = sum(1 << c for c in colors)
    out = collections.defaultdict(list)
    for e in edges: out[e[1]].append(e)
    kept = collections.defaultdict(list)
    heap = [(0, 0, (start,), "", start, None, 0, 0, 0, 0)]   # cost, time, path, voucher, node, color, checkpoints, mask, energy, risk
    while heap:
        cost, t, path, v, u, col, seen, mask, en, rk = heapq.heappop(heap)
        if u == goal and seen == 3 and v and mask == allmask: return cost, t, path, v
        key = (u, col, seen, bool(v), mask)
        if any(c2 <= cost and t2 <= t and e2 <= en and r2 <= rk and (c2 < cost or (p2, v2) <= (path, v))
               for c2, t2, e2, r2, p2, v2 in kept[key]): continue
        kept[key].append((cost, t, en, rk, path, v))
        for eid, _, w, toll, dur, e_, r_, c, per, pha, span in out[u]:
            dep = t
            while (dep - pha) % per >= span: dep += 1
            arr = dep + dur
            if arr > net["deadline"] or en+e_ > net["energy"] or rk+r_ > net["risk"]: continue
            fee = 0 if col is None or col == c else net["change_fee"]
            s2 = seen
            if w == cp[0]: s2 |= 1
            if w == cp[1] and (s2 & 1 or not ordered): s2 |= 2
            opts = [(toll, v)]
            if not v and seen & 1 and c == net["permit_color"]:
                opts.append((max(0, toll - net["permit_discount"]), eid))
            for tl, v2 in opts:
                heapq.heappush(heap, (cost+tl+fee, arr, path+(w,), v2, w, c, s2, mask | 1 << c, en+e_, rk+r_))
    raise ValueError("no route")

@solver("Violet Transit: Curfew Network")
def violet(files, text):
    net = files["network.json"]
    cost, t, path, v = voucher_route(net, net["edges"])
    return checked(files, [">".join(path) + f"|{v}|{cost}|{t}"])

@solver("Blackout Timetable")
def blackout(files, text):
    g, net = files["gate-experiments.json"], files["network.json"]; lo, hi = g["period_range"]
    sched = {}
    for gate in g["gates"]:
        false = gate.get("false_observations", g.get("false_per_gate"))
        fits = []
        for p in range(lo, hi+1):
            for a in range(p):
                for s in range(1, p):
                    bad = sum(int((t-a) % p < s) != ok for t, ok in gate["observations"])
                    fits.append((bad, p, a, s))
        fits.sort()
        best = [f for f in fits if f[0] == (false if false is not None else fits[0][0])]
        assert len(best) == 1, (gate["gate"], fits[:4])
        sched[gate["gate"]] = best[0][1:]
    edges = [e[:8] + list(sched[e[8]]) for e in net["edges"]]
    head = ";".join(f"{k}:{p},{a},{s}" for k, (p, a, s) in sorted(sched.items()))
    out = []
    for ordered in (True, False):
        cost, t, path, v = voucher_route(net, edges, ordered)
        out.append(f"{head}|" + ">".join(path) + f"|{v}|{cost}|{t}")
    return checked(files, out)

@solver("Red Dispatch: Shared Rig")
def rig(files, text):
    from ortools.sat.python import cp_model
    d = files["schedule.json"]; J = d["jobs"]; n = len(J)
    opts = []                                              # (crew, first, second, cost, rig times)
    for k, crew in enumerate(d["crews"]):
        fee = d["fees"][k]
        for a in range(n):
            for b in range(n):
                if a == b or fee[a] is None or fee[b] is None or d["transfer_fee"][a][b] is None: continue
                travel = d["initial_travel"][k][a]
                s1 = max(J[a]["earliest"], crew["ready"] + travel); f1 = s1 + J[a]["duration"]
                s2 = max(J[b]["earliest"], f1 + d["transfer_time"][a][b]); f2 = s2 + J[b]["duration"]
                if f1 > J[a]["latest_finish"] or f2 > J[b]["latest_finish"]: continue
                use = (list(range(s1, f1)) if J[a]["equipment"] else []) + (list(range(s2, f2)) if J[b]["equipment"] else [])
                opts.append((k, a, b, fee[a] + fee[b] + d["transfer_fee"][a][b] + travel*d["travel_charge"], use))
    m = cp_model.CpModel(); x = [m.new_bool_var(str(i)) for i in range(len(opts))]
    for k in range(len(d["crews"])): m.add_exactly_one(x[i] for i, o in enumerate(opts) if o[0] == k)
    for j in range(n): m.add_exactly_one(x[i] for i, o in enumerate(opts) if j in (o[1], o[2]))
    for t in {t for o in opts for t in o[4]}: m.add_at_most_one(x[i] for i, o in enumerate(opts) if t in o[4])
    cost = sum(o[3]*v for o, v in zip(opts, x))
    s = cp_model.CpSolver()
    m.minimize(cost); assert s.solve(m) == cp_model.OPTIMAL
    best = int(s.objective_value); m.add(cost == best)
    out = []
    for k, crew in sorted(enumerate(d["crews"]), key=lambda t: t[1]["id"]):
        rank = [(J[o[1]]["id"], J[o[2]]["id"], i) for i, o in enumerate(opts) if o[0] == k]
        order = {i: r for r, (_, _, i) in enumerate(sorted(rank))}
        m.minimize(sum(order[i]*x[i] for i in order)); assert s.solve(m) == cp_model.OPTIMAL
        i = next(i for i in order if s.value(x[i])); m.add(x[i] == 1)
        out.append(f"{crew['id']}:{J[opts[i][1]]['id']}>{J[opts[i][2]]['id']}")
    return checked(files, ["|".join(out) + f"|{best}"])

@solver("Composite Register")
def composite(files, text):
    import random
    d = files["observations.json"]; p = d["p"]; P = d["probes"]; dim = len(P[0][0]); rnd = random.Random(1)
    M = []
    for r in range(dim):
        rows = [x + [1, y[r]] for x, y in P]
        for _ in range(100000):
            sol = solve_mod(rnd.sample(rows, dim+1), p)
            if sol and sum(sum(a*v for a, v in zip(row, sol)) % p != row[-1] for row in rows) <= 5: break
        else:
            raise ValueError("no row")
        M.append(sol)
    out = []
    for y in d["target"]:
        out += solve_mod([m[:dim] + [(v - m[dim]) % p] for m, v in zip(M, y)], p)
    return checked(files, [bytes(out).rstrip(b"\0").decode()])

@solver("Ivory Mosaic: Missing Runs")
def ivory(files, text):
    from ortools.sat.python import cp_model
    d = files["damaged-clues.json"]; N = d["size"]; m = cp_model.CpModel()
    x = [[m.new_bool_var(f"c{r}_{c}") for c in range(N)] for r in range(N)]
    def line(cells, clue):
        runs = clue["runs"]; ids = {}; trans = []
        sid = lambda s: ids.setdefault(s, len(ids))
        start = ("gap", 0); todo, seen, final = [start], {start}, []
        while todo:
            s = todo.pop(); kind, k = s[0], s[1]
            nxt = []
            if kind == "gap":
                nxt.append((0, s))
                if k < len(runs): nxt.append((1, ("run", k, 1 if runs[k] is not None else 0)))
                if k == len(runs): final.append(sid(s))
            else:
                ln, want = s[2], runs[k]
                if want is None:
                    nxt += [(1, s), (0, ("gap", k+1))]
                    done = True
                else:
                    if ln < want: nxt.append((1, ("run", k, ln+1)))
                    done = ln == want
                    if done: nxt.append((0, ("gap", k+1)))
                if done and k == len(runs)-1: final.append(sid(s))
            for bit, t in nxt:
                trans.append((sid(s), bit, sid(t)))
                if t not in seen: seen.add(t); todo.append(t)
        m.add_automaton(cells, sid(start), final, trans)
        m.add(sum(cells) == clue["total"])
    for r in range(N): line(x[r], d["rows"][r])
    for c in range(N): line([x[r][c] for r in range(N)], d["columns"][c])
    h = N//2
    for (r0, c0), want in zip(((0, 0), (0, h), (h, 0), (h, h)), d["quadrants"]):
        m.add(sum(x[r][c] for r in range(r0, r0+h) for c in range(c0, c0+h)) == want)
    m.add(sum(x[i][i] for i in range(N)) == d["diagonals"][0]); m.add(sum(x[i][N-1-i] for i in range(N)) == d["diagonals"][1])
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = 500
    assert s.solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    return checked(files, ["".join(str(s.value(v)) for row in x for v in row)])

@solver("Causal Order")
def causal(files, text):
    import zlib
    from ortools.sat.python import cp_model
    d = files["chronology.json"]; ev = d["events"]; n = len(ev); m = cp_model.CpModel()
    pos = {e: m.new_int_var(0, n-1, e) for e in ev}
    m.add_all_different(pos.values())
    for a, b in d["precedence"]: m.add(pos[a] < pos[b])
    for g in d["groups"]:
        m.add(sum(pos[e] for e in g["members"]) == g["slot_sum"])
        m.add(sum((i+1)*pos[e] for i, e in enumerate(sorted(g["members"]))) == g["weighted"])
    found = []
    class Stop(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(self):
            order = ",".join(sorted(ev, key=lambda e: self.value(pos[e])))
            if zlib.crc32(order.encode()) == d["order_crc32"]:
                found.append(order); self.stop_search()
    s = cp_model.CpSolver(); s.parameters.enumerate_all_solutions = True; s.parameters.max_time_in_seconds = 500
    s.solve(m, Stop())
    return checked(files, found)

@solver("Unglossed Register")
def unglossed(files, text):
    import zlib
    lex, long_ = files["compound-lexicon.json"], files["long-inscription.json"]
    lo, hi, syms, ex = lex["minimum_lexeme_length"], lex["maximum_lexeme_length"], lex["symbols"], lex["examples"]
    subs = lambda s: {s[i:i+n] for n in range(lo, hi+1) for i in range(len(s)-n+1)}
    cand = {c: None for c in syms}
    for e in ex:
        for k, g in enumerate(e["gloss"]):
            s = e["encoded"]
            here = {w for w in subs(s) if (k != 0 or s.startswith(w)) and (k != 2 or s.endswith(w))}
            cand[g] = here if cand[g] is None else cand[g] & here
    def propagate(cand):
        while True:
            changed = False
            for e in ex:
                s, g = e["encoded"], e["gloss"]; ok = [set(), set(), set()]
                for a in cand[g[0]]:
                    if not s.startswith(a): continue
                    for b in cand[g[1]]:
                        c = s[len(a)+len(b):]
                        if s.startswith(a+b) and c in cand[g[2]]:
                            w = (a, b, c)
                            if all(w[i] == w[j] if g[i] == g[j] else not (w[i].startswith(w[j]) or w[j].startswith(w[i]))
                                   for i in range(3) for j in range(i)):
                                for i in range(3): ok[i].add(w[i])
                for i in range(3):
                    new = cand[g[i]] & ok[i]
                    if new != cand[g[i]]: cand[g[i]] = new; changed = True
            for c, v in list(cand.items()):
                if len(v) == 1:
                    w = next(iter(v))
                    for o in syms:
                        if o != c:
                            new = {u for u in cand[o] if not (u.startswith(w) or w.startswith(u))}
                            if new != cand[o]: cand[o] = new; changed = True
            if any(not v for v in cand.values()): return None
            if not changed: return cand
    def search(cand):
        cand = propagate(cand)
        if cand is None: return None
        open_ = [c for c in syms if len(cand[c]) > 1]
        if not open_: yield_ = decode(cand); return yield_
        c = min(open_, key=lambda c: len(cand[c]))
        for w in sorted(cand[c]):
            trial = dict(cand); trial[c] = {w}
            r = search(trial)
            if r: return r
        return None
    def decode(cand):
        table = {next(iter(v)): c for c, v in cand.items()}
        s, out, i = long_["encoded"], "", 0
        while i < len(s):
            w = next((s[i:i+n] for n in range(lo, hi+1) if s[i:i+n] in table), None)
            if w is None: return None
            out += table[w]; i += len(w)
        if len(out) != long_["symbol_count"] or zlib.crc32(out.encode()) != long_["crc32"]: return None
        return out + "|" + ",".join(next(iter(cand[c])) for c in syms)
    res = search(cand)
    assert res, "no dictionary"
    return checked(files, [res])

@solver("Fracture Plane")
def fracture(files, text):
    d = files["polygon.json"]; n = d["vertices"]; W = d["diagonal_cost"]
    best = {(i, i+1): (0, []) for i in range(n-1)}
    for length in range(2, n):
        for i in range(n-length):
            j = i+length; opts = []
            for k in range(i+1, j):
                cost = best[i, k][0] + best[k, j][0]; diags = best[i, k][1] + best[k, j][1]
                for a, b in ((i, k), (k, j)):
                    if b-a > 1: cost += W[a][b]; diags = diags + [(a, b)]
                opts.append((cost, sorted(diags)))
            best[i, j] = min(opts)
    cost, diags = best[0, n-1]
    assert len(diags) == n-3
    return checked(files, [f"{cost}|" + ",".join(f"{a}-{b}" for a, b in diags)])
