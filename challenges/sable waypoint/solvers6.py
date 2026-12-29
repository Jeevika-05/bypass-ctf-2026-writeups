import hashlib, json, math, re, random, heapq
import numpy as np
from ortools.sat.python import cp_model
from collections import Counter, defaultdict

# ------------------------------------------------------------------
# 89. Hidden Dendrite (robust ultrametric tree via mode + clustering)
# ------------------------------------------------------------------
def solve_hidden_dendrite(data, text=""):
    leaves = data["leaves"]
    n = len(leaves)
    cnts = defaultdict(Counter)
    for a, b, d in data["replicates"]:
        key = (a, b) if a < b else (b, a)
        cnts[key][int(d)] += 1
    dist = {k: c.most_common(1)[0][0] for k, c in cnts.items()}

    # Agglomerative clustering by increasing height
    clusters = [{lf} for lf in leaves]
    merges = []
    while len(clusters) > 1:
        best = None
        for i in range(len(clusters)):
            ci = clusters[i]
            for j in range(i + 1, len(clusters)):
                cj = clusters[j]
                # All cross pairs have the exact same ultrametric height
                a = next(iter(ci))
                b = next(iter(cj))
                key = (a, b) if a < b else (b, a)
                h = dist[key]
                if best is None or h < best[0]:
                    best = (h, i, j)
        h, i, j = best
        merged = clusters[i] | clusters[j]
        merges.append((h, sorted(merged)))
        clusters[i] = merged
        del clusters[j]

    merges.sort(key=lambda x: x[0])
    return ";".join(f"{h}:{','.join(ms)}" for h, ms in merges)

# ------------------------------------------------------------------
# 90. Locked Circuit: Clockwork Labyrinth (Dijkstra on augmented state)
# ------------------------------------------------------------------
def solve_locked_circuit_clockwork_labyrinth(data, text=""):
    grid = data["rows"]
    H = len(grid)
    W = len(grid[0])
    t_lim = data["time_limit"]

    sr = sc = xr = xc = None
    for r in range(H):
        for c in range(W):
            if grid[r][c] == "S":
                sr, sc = r, c
            elif grid[r][c] == "X":
                xr, xc = r, c

    # State: (r, c, keys_ever_picked, doors_open, switches, t_mod_5)
    # Wait: key k available iff (keys_ever_picked has k) AND (doors_open does NOT have k)
    init_state = (sr, sc, 0, 0, 0, 0)
    # Priority queue: (time, moves_str, state)
    # Since moves are ordered D, L, R, U, W, first pop of goal is guaranteed optimal (time, moves_str)!
    pq = [(0, "", init_state)]
    seen = set()

    # Use numeric path? Keep string moves since length <= 148 and few states with same t!
    moves = [("D", 1, 0), ("L", 0, -1), ("R", 0, 1), ("U", -1, 0)]
    best_dist = {}

    while pq:
        t, path, st = heapq.heappop(pq)
        if st in seen:
            continue
        seen.add(st)
        r, c, kg, do, sw, tm = st
        if r == xr and c == xc and kg == 7 and do == 7 and sw == 15:
            return f"{t}|{path}"
        if t >= t_lim:
            continue

        # Move W (wait 1 tick, no toggle/collect, allowed even on a gate)
        nt = t + 1
        if nt <= t_lim:
            nst = (r, c, kg, do, sw, nt % 5)
            if nst not in seen:
                heapq.heappush(pq, (nt, path + "W", nst))

        # Orthogonal moves
        for ch, dr, dc in moves:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < H and 0 <= nc < W):
                continue
            cell = grid[nr][nc]
            if cell == "#":
                continue
            cost = 3 if cell == "~" else 1
            nt = t + cost
            if nt > t_lim:
                continue

            nkg, ndo, nsw = kg, do, sw
            if cell in "abc":
                bit = 1 << (ord(cell) - ord("a"))
                nkg |= bit
            elif cell in "ABC":
                bit = 1 << (ord(cell) - ord("A"))
                if not (ndo & bit):
                    if not (nkg & bit):
                        continue
                    ndo |= bit
            elif cell in "1234":
                bit = 1 << (int(cell) - 1)
                nsw ^= bit
            elif cell == "!":
                if nsw != 15:
                    continue
            elif cell == "%":
                # bits 1 and 3 (1-based -> 0-based bits 0 and 2)
                if (nsw & 5) != 5:
                    continue
            elif cell == "?":
                if nt % 5 not in (0, 1):
                    continue
            elif cell == "X":
                if not (nkg == 7 and ndo == 7 and nsw == 15):
                    continue

            nst = (nr, nc, nkg, ndo, nsw, nt % 5)
            if nst not in seen:
                heapq.heappush(pq, (nt, path + ch, nst))

    raise RuntimeError("Clockwork Labyrinth: no valid route within time limit")

# ------------------------------------------------------------------
# 91. Mixed Radix (recover digit permutation + decode)
# ------------------------------------------------------------------
def solve_mixed_radix(data, text=""):
    bases = data["bases"]
    probes = data["probes"]
    target = data["target"]
    k = len(bases)

    def to_mr(n):
        ds = []
        for b in bases:
            ds.append(n % b)
            n //= b
        return ds

    # Find exported slot j for each canonical slot i
    p_canon = [(to_mr(n), exp) for n, exp in probes]
    inv = []  # canonical slot i -> exported slot j
    for i in range(k):
        hits = [j for j in range(k) if all(c[i] == e[j] for c, e in p_canon)]
        assert len(hits) == 1, f"Ambiguous mixed radix slot {i}: {hits}"
        inv.append(hits[0])

    # Unpermute target and convert back to decimal
    val = 0
    mult = 1
    for i in range(k):
        d = target[inv[i]]
        val += d * mult
        mult *= bases[i]
    ans = str(val)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 92. Relative Datum (5x 3D signed-perm+scale frames + trilateration)
# ------------------------------------------------------------------
def solve_relative_datum(files, text=""):
    from itertools import permutations, product
    ctrl = files["relative-control.json"]
    br = files["beacon-ranges.json"]
    frames = ctrl["frames"]
    glob_f = ctrl["global_frame"]
    scales = ctrl["scales"]
    need_pair = ctrl["genuine_per_pair"]

    tlist = list(
        (perm, signs)
        for perm in permutations(range(3))
        for signs in product((1, -1), repeat=3)
    )

    by_pair = defaultdict(list)
    for t in ctrl["ties"]:
        by_pair[(t["a"], t["b"])].append(t)

    # Fit transform between ANY connected pair (a -> b) using Fraction exact arithmetic:
    # g(a) == g(b)  =>  b = s_rel * perm_signs(a) + off_rel
    from fractions import Fraction
    def fit_pair(ties):
        # ties: list of (src_pt, dst_pt) -> find dst = sc * perm_signs(src) + off (sc in scales or 1/scales or ratios)
        # More generally: check ratio s1/s2 for s1, s2 in scales!
        rat_scales = sorted({Fraction(s1, s2) for s1 in scales for s2 in scales})
        best = (0, None)
        for perm, signs in tlist:
            for sc in rat_scales:
                cnt = Counter()
                for loc, dst in ties:
                    rx = sc * signs[0] * loc[perm[0]]
                    ry = sc * signs[1] * loc[perm[1]]
                    rz = sc * signs[2] * loc[perm[2]]
                    cnt[(dst[0] - rx, dst[1] - ry, dst[2] - rz)] += 1
                off, hits = cnt.most_common(1)[0]
                if hits > best[0]:
                    best = (hits, (perm, signs, sc, off))
                if hits == need_pair:
                    return (perm, signs, sc, off)
        return best[1] if best[0] == need_pair else None

    def apply_tx(tx, pt):
        perm, signs, sc, off = tx
        return (
            sc * signs[0] * pt[perm[0]] + off[0],
            sc * signs[1] * pt[perm[1]] + off[1],
            sc * signs[2] * pt[perm[2]] + off[2],
        )

    def compose_tx(tx_bc, tx_ab):
        # Apply tx_ab (a -> b), then tx_bc (b -> c) -> (a -> c)
        p1, s1, sc1, o1 = tx_ab
        p2, s2, sc2, o2 = tx_bc
        p = tuple(p1[p2[i]] for i in range(3))
        s = tuple(s2[i] * s1[p2[i]] for i in range(3))
        sc = sc2 * sc1
        o = apply_tx(tx_bc, o1)
        return (p, s, sc, o)

    # BFS from glob_f (identity)
    frame_tx = {glob_f: ((0, 1, 2), (1, 1, 1), Fraction(1), (Fraction(0), Fraction(0), Fraction(0)))}
    queue = [glob_f]
    while queue and len(frame_tx) < len(frames):
        cur = queue.pop(0)
        for nxt in frames:
            if nxt in frame_tx:
                continue
            if (nxt, cur) in by_pair:
                ties = [(t["a_local"], t["b_local"]) for t in by_pair[(nxt, cur)]]
            elif (cur, nxt) in by_pair:
                ties = [(t["b_local"], t["a_local"]) for t in by_pair[(cur, nxt)]]
            else:
                continue
            tx_nxt_cur = fit_pair(ties)
            if tx_nxt_cur is not None:
                frame_tx[nxt] = compose_tx(frame_tx[cur], tx_nxt_cur)
                queue.append(nxt)
    assert len(frame_tx) == len(frames), f"Unconnected frames: {set(frames) - set(frame_tx)}"

    def to_global(fr, pt):
        res = apply_tx(frame_tx[fr], pt)
        assert all(c.denominator == 1 for c in res), f"Non-integer global coord {res}"
        return (res[0].numerator, res[1].numerator, res[2].numerator)

    bad_ctrl = sorted(
        t["id"] for t in ctrl["ties"]
        if to_global(t["a"], t["a_local"]) != to_global(t["b"], t["b_local"])
    )

    granges = [(s["id"], *to_global(s["frame"], s["local"]), int(s["squared_range"])) for s in br["stations"]]
    need_r = br["genuine_ranges"]
    b_lo, b_hi = br["bounds"]

    # 3D trilateration RANSAC: 4 stations -> 3 linear equations in (x, y, z)
    def solve_3x3(A, b):
        # exact integer Cramer's rule
        def det3(M):
            return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1])
                  - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
                  + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
        d = det3(A)
        if d == 0:
            return None
        res = []
        for col in range(3):
            Mc = [row[:] for row in A]
            for r in range(3):
                Mc[r][col] = b[r]
            nc = det3(Mc)
            if nc % d != 0:
                return None
            res.append(nc // d)
        return tuple(res)

    rng = random.Random(42)
    for _ in range(10000):
        (_, x0, y0, z0, d0), (_, x1, y1, z1, d1), (_, x2, y2, z2, d2), (_, x3, y3, z3, d3) = rng.sample(granges, 4)
        s0 = x0 * x0 + y0 * y0 + z0 * z0
        A = [
            [2 * (x1 - x0), 2 * (y1 - y0), 2 * (z1 - z0)],
            [2 * (x2 - x0), 2 * (y2 - y0), 2 * (z2 - z0)],
            [2 * (x3 - x0), 2 * (y3 - y0), 2 * (z3 - z0)],
        ]
        b = [
            d0 - d1 + x1 * x1 + y1 * y1 + z1 * z1 - s0,
            d0 - d2 + x2 * x2 + y2 * y2 + z2 * z2 - s0,
            d0 - d3 + x3 * x3 + y3 * y3 + z3 * z3 - s0,
        ]
        pt = solve_3x3(A, b)
        if pt is None:
            continue
        tx, ty, tz = pt
        if not (b_lo <= tx <= b_hi and b_lo <= ty <= b_hi and b_lo <= tz <= b_hi):
            continue
        hits = sum(1 for _, gx, gy, gz, d2 in granges if (tx - gx) ** 2 + (ty - gy) ** 2 + (tz - gz) ** 2 == d2)
        if hits == need_r:
            bad_r = sorted(rid for rid, gx, gy, gz, d2 in granges if (tx - gx) ** 2 + (ty - gy) ** 2 + (tz - gz) ** 2 != d2)
            return f"{tx},{ty},{tz}|{','.join(bad_ctrl)}|{','.join(bad_r)}"
    raise RuntimeError("Relative Datum: no genuine beacon found")

# ------------------------------------------------------------------
# 93. The Twelve Notices (affine clocks mod 10007 + event ordering)
# ------------------------------------------------------------------
def solve_the_twelve_notices(data, text=""):
    p = 10007
    cal = defaultdict(list)
    for dev, t, raw in data["calibration"]:
        cal[dev].append((int(t), int(raw)))
    params = {}
    for dev, pts in cal.items():
        best = (0, None)
        for a in range(2, 8):
            cnt = Counter((raw - a * t) % p for t, raw in pts)
            b, hits = cnt.most_common(1)[0]
            if hits > best[0]:
                best = (hits, (a, b))
        params[dev] = best[1]

    ev_votes = defaultdict(Counter)
    for dev, eid, raw in data["logs"]:
        a, b = params[dev]
        t = ((int(raw) - b) * pow(a, -1, p)) % p
        if 1000 <= t <= 4000:
            ev_votes[eid][t] += 1

    ev_times = []
    for eid, cnt in ev_votes.items():
        t, _ = cnt.most_common(1)[0]
        ev_times.append((t, eid))
    ev_times.sort()
    ans = ",".join(eid for _, eid in ev_times)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 94. Weighted Syntax (CYK DP with lex-smallest serialized tree)
# ------------------------------------------------------------------
def solve_weighted_syntax(data, text=""):
    syms = data["symbols"]
    terms = data["terminals"]
    leaf = data["leaf_costs"]
    rules = data["rules"]
    root = data["root"]
    n = len(terms)

    # dp[i][j][S] = (min_cost, lex_smallest_str) for span [i, j)
    dp = [[{} for _ in range(n + 1)] for _ in range(n)]
    for i in range(n):
        t = terms[i]
        for s in syms:
            dp[i][i + 1][s] = (leaf[s][t], f"{s}({t})")

    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length
            cell = dp[i][j]
            for par, lsym, rsym, rcost in rules:
                for mid in range(i + 1, j):
                    lv = dp[i][mid].get(lsym)
                    if lv is None:
                        continue
                    rv = dp[mid][j].get(rsym)
                    if rv is None:
                        continue
                    c = rcost + lv[0] + rv[0]
                    prev = cell.get(par)
                    if prev is None or c <= prev[0]:
                        tree = f"{par}({lv[1]},{rv[1]})"
                        cand = (c, tree)
                        if prev is None or cand < prev:
                            cell[par] = cand

    opt_cost, opt_tree = dp[0][n][root]
    return f"{opt_cost}|{opt_tree}"


