import hashlib, json, math, re
import numpy as np
from ortools.sat.python import cp_model
from collections import Counter, defaultdict

# ------------------------------------------------------------------
# 61. Factory Interlock (greedy-dispatch job shop, min makespan + lex)
# ------------------------------------------------------------------
def solve_factory_interlock(data, text=""):
    m = data["machines"]
    jobs = data["jobs"]
    nj = len(jobs)
    total_ops = sum(len(j) for j in jobs)
    rem_work = [[sum(d for _, d in j[k:]) for k in range(len(j))] + [0] for j in jobs]

    # First find exact optimal makespan via CP-SAT (with Wait allowed? Wait: non-delay / greedy dispatch!)
    # Check using exact BFS/branch-and-bound on greedy dispatch rule!
    best_ms = [10**9]
    best_seq = [None]

    def dfs(job_op, job_r, mach_r, seq, cur_ms):
        if len(seq) == total_ops:
            if cur_ms < best_ms[0]:
                best_ms[0] = cur_ms
                best_seq[0] = tuple(seq)
            return
        # Lower bound: max over jobs of job_r[j] + rem_work[j][job_op[j]],
        # and max over machines of mach_r[mc] + sum remaining durations on mc
        lb = cur_ms
        m_rem = [0] * m
        for j in range(nj):
            k = job_op[j]
            if k < len(jobs[j]):
                lb = max(lb, job_r[j] + rem_work[j][k])
                for mc, dur in jobs[j][k:]:
                    m_rem[mc] += dur
        for mc in range(m):
            if m_rem[mc] > 0:
                lb = max(lb, mach_r[mc] + m_rem[mc])
        if lb >= best_ms[0]:
            return

        # Memoization? No, 5 jobs * 3 ops is tiny with strong LB!
        # Try job indices 0..nj-1 in ascending order so first hit at optimal makespan is lex-smallest!
        # Wait: first pass find opt_ms using shortest-bound ordering, second pass exact lex DFS!
        for j in range(nj):
            k = job_op[j]
            if k >= len(jobs[j]):
                continue
            mc, dur = jobs[j][k]
            st = job_r[j] if job_r[j] >= mach_r[mc] else mach_r[mc]
            fn = st + dur
            if fn + rem_work[j][k + 1] >= best_ms[0]:
                continue
            oj, om = job_r[j], mach_r[mc]
            job_op[j] = k + 1
            job_r[j] = fn
            mach_r[mc] = fn
            seq.append(j)
            dfs(job_op, job_r, mach_r, seq, max(cur_ms, fn))
            seq.pop()
            job_op[j] = k
            job_r[j] = oj
            mach_r[mc] = om

    # Quick upper bound via CP-SAT / greedy
    import heapq
    # Dijkstra over states (ms, seq, job_op, job_r, mach_r) finds exact optimal (ms, seq) FIRST!!
    init = (tuple([0] * nj), tuple([0] * nj), tuple([0] * m))
    # Use (cur_ms, lb, seq, ...) or simply (lb, seq, ...) as admissible A*!!
    def calc_lb(jo, jr, mr, cur_ms):
        lb = cur_ms
        m_rem = [0] * m
        for j in range(nj):
            k = jo[j]
            if k < len(jobs[j]):
                v = jr[j] + rem_work[j][k]
                if v > lb:
                    lb = v
                for mc, dur in jobs[j][k:]:
                    m_rem[mc] += dur
        for mc in range(m):
            if m_rem[mc]:
                v = mr[mc] + m_rem[mc]
                if v > lb:
                    lb = v
        return lb

    pq = [(calc_lb(init[0], init[1], init[2], 0), 0, (), init[0], init[1], init[2])]
    seen = {}
    while pq:
        lb, cur_ms, seq, jo, jr, mr = heapq.heappop(pq)
        if len(seq) == total_ops:
            return f"{cur_ms}|{','.join(str(x) for x in seq)}"
        state = (jo, jr, mr)
        if state in seen and seen[state] <= seq:
            continue
        seen[state] = seq
        for j in range(nj):
            k = jo[j]
            if k >= len(jobs[j]):
                continue
            mc, dur = jobs[j][k]
            st = jr[j] if jr[j] >= mr[mc] else mr[mc]
            fn = st + dur
            njo = jo[:j] + (k + 1,) + jo[j + 1 :]
            njr = jr[:j] + (fn,) + jr[j + 1 :]
            nmr = mr[:mc] + (fn,) + mr[mc + 1 :]
            nms = fn if fn > cur_ms else cur_ms
            nlb = calc_lb(njo, njr, nmr, nms)
            heapq.heappush(pq, (nlb, nms, seq + (j,), njo, njr, nmr))
    raise RuntimeError("Factory Interlock failed")

# ------------------------------------------------------------------
# 62. Last Logbook: Anonymous Media (hash-chain + clock-offset join)
# ------------------------------------------------------------------
def solve_last_logbook_anonymous_media(files, text=""):
    hdr_data = files["headers.json"]
    amber_frags = files["amber.json"]["fragments"]
    obs_frags = files["obsidian.json"]["fragments"]

    # Determine clock offset per medium
    cal = defaultdict(Counter)
    for row in hdr_data["clock_calibration"]:
        med = row.get("medium") or row.get("media") or row.get("source")
        cal[med][row["raw"] - row["trusted"]] += 1
    offsets = {med: cnt.most_common(1)[0][0] for med, cnt in cal.items()}
    amb_off = offsets["amber"]
    obs_off = offsets["obsidian"]

    amb_by_t = defaultdict(list)
    for f in amber_frags:
        amb_by_t[f["raw_time"] - amb_off].append(f["fragment"])
    obs_by_t = defaultdict(list)
    for f in obs_frags:
        obs_by_t[f["raw_time"] - obs_off].append(f["fragment"])

    by_digest = defaultdict(list)
    for h in hdr_data["headers"]:
        by_digest[h["digest"]].append(h)

    terminal = hdr_data["terminal"]
    genesis = hdr_data["genesis"]
    n_rec = hdr_data["records"]

    def match_payload(h):
        hid, seq, tm, parent, dig = h["id"], h["sequence"], h["time"], h["parent"], h["digest"]
        as_ = []
        os_ = []
        for dt in range(-2, 3):
            as_.extend(amb_by_t.get(tm + dt, ()))
            os_.extend(obs_by_t.get(tm + dt, ()))
        for a in as_:
            prefix = f"{hid}|{seq}|{tm}|{a}".encode("utf-8")
            for o in os_:
                if hashlib.sha256(prefix + f"{o}|{parent}".encode("utf-8")).hexdigest() == dig:
                    return a + o
        return None

    # Walk backwards from terminal to genesis
    def dfs(dig, exp_seq):
        for h in by_digest.get(dig, ()):
            if h["sequence"] != exp_seq:
                continue
            pay = match_payload(h)
            if pay is None:
                continue
            if exp_seq == 0:
                if h["parent"] == genesis:
                    return [(h["id"], pay)]
            else:
                rest = dfs(h["parent"], exp_seq - 1)
                if rest is not None:
                    rest.append((h["id"], pay))
                    return rest
        return None

    chain = dfs(terminal, n_rec - 1)
    assert chain is not None and len(chain) == n_rec, "Last Logbook chain not found"
    ids_str = ",".join(x[0] for x in chain)
    pay_sha = hashlib.sha256("".join(x[1] for x in chain).encode("utf-8")).hexdigest()
    return f"{ids_str}|{pay_sha}"

# ------------------------------------------------------------------
# 63. Rotated Bit Bus (32-bit permutation + XOR mask with bit errors)
# ------------------------------------------------------------------
def solve_rotated_bit_bus(data, text=""):
    probes = data["probes"]
    target = data["target"]
    target_sha = data.get("answer_sha256")

    mapping = []  # out_bit j -> (src_bit i, flip)
    for j in range(32):
        best = None
        for i in range(32):
            same = sum(1 for x, y in probes if ((x >> i) & 1) == ((y >> j) & 1))
            if best is None or same > best[0]:
                best = (same, i, 0)
            if len(probes) - same > best[0]:
                best = (len(probes) - same, i, 1)
        mapping.append((best[1], best[2]))

    raw = bytearray()
    for y in target:
        x = 0
        for j, (i, flip) in enumerate(mapping):
            bit = ((y >> j) & 1) ^ flip
            x |= (bit << i)
        raw.extend(x.to_bytes(4, "little"))
    ans = bytes(raw).rstrip(b"\x00").decode("ascii")
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha
    return ans

# ------------------------------------------------------------------
# 64. Residue Chronicle (noisy affine mod p channels + CRT decoding)
# ------------------------------------------------------------------
def solve_residue_chronicle(files, text=""):
    import random
    from sympy.ntheory.modular import crt

    cal = files["channel-calibration.json"]
    cap = files["captures.json"]
    cap_map = {r["channel"]: r["captured"] for r in cap["records"]}
    bit_limit = cap["bit_limit"]
    faults = cap["faults"]
    target_sha = cap["sha256"]

    # Recover (gain, bias) per channel
    obs = []  # (channel, mod, recovered_residue)
    for ch in cal["channels"]:
        cid = ch["channel"]
        p = ch["modulus"]
        vecs = ch["test_vectors"]
        cnt = Counter()
        for i in range(len(vecs)):
            x1, y1 = vecs[i]
            for j in range(i + 1, len(vecs)):
                x2, y2 = vecs[j]
                dx = (x2 - x1) % p
                if dx == 0:
                    continue
                g = ((y2 - y1) * pow(dx, -1, p)) % p
                if g == 0:
                    continue
                b = (y1 - g * x1) % p
                cnt[(g, b)] += 1
        g, b = cnt.most_common(1)[0][0]
        r = ((cap_map[cid] - b) * pow(g, -1, p)) % p
        obs.append((cid, p, r))

    # Choose subset size k minimal such that prod of k smallest primes > 2^bit_limit
    mods_sorted = sorted(o[1] for o in obs)
    prod = 1
    k = 0
    limit = 1 << bit_limit
    while prod < limit:
        prod *= mods_sorted[k]
        k += 1

    # Random subset CRT (E[trials] ~ 337 for n=24, f=5, k=15)
    rng = random.Random(42)
    n = len(obs)
    need = n - faults
    nbytes = (bit_limit + 7) // 8
    for _ in range(50000):
        sub = rng.sample(obs, k)
        val, _ = crt([s[1] for s in sub], [s[2] for s in sub])
        if val >= limit:
            continue
        val = int(val)
        hits = sum(1 for _, p, r in obs if val % p == r)
        if hits >= need:
            if hashlib.sha256(val.to_bytes(nbytes, "big")).hexdigest() == target_sha:
                bad = sorted(cid for cid, p, r in obs if val % p != r)
                return f"{val}|{','.join(bad)}"
    raise RuntimeError("Residue Chronicle: CRT decoding failed")

# ------------------------------------------------------------------
# 65. Fractional Press (exact integer arithmetic decoding)
# ------------------------------------------------------------------
def solve_fractional_press(data, text=""):
    import zlib as _zlib
    alpha = data["alphabet"]
    weights = data["weights"]
    length = data["length"]
    tag = int(data["tag_hex"], 16)
    den_pow = data["denominator_power"]
    target_crc = data["crc32"]

    W = sum(weights)
    cum = [0]
    for w in weights:
        cum.append(cum[-1] + w)

    # Represent exact tag as tag / 2^den_pow
    # At each step: scaled = tag_num / tag_den in [0, 1) -> find i with cum[i]/W <= scaled < cum[i+1]/W
    # i.e. cum[i] * tag_den <= tag_num * W < cum[i+1] * tag_den
    num = tag
    den = 1 << den_pow
    out = []
    for _ in range(length):
        lhs = num * W
        found = None
        for i in range(len(weights)):
            if cum[i] * den <= lhs < cum[i + 1] * den:
                found = i
                break
        assert found is not None, "Arithmetic decoding interval error"
        out.append(alpha[found])
        # Update: new_tag = (tag - cum[i]/W) / (weights[i]/W) = (num*W - cum[i]*den) / (den * weights[i])
        num = lhs - cum[found] * den
        den = den * weights[found]
    msg = "".join(out)
    assert (_zlib.crc32(msg.encode("ascii")) & 0xFFFFFFFF) == target_crc, "Fractional Press CRC mismatch"
    return msg

# ------------------------------------------------------------------
# 66. Walking Survey (2D grid walk under unknown direction mapping)
# ------------------------------------------------------------------
def solve_walking_survey(data, text=""):
    from itertools import permutations
    base = data["base"]
    H = len(base)
    W = len(base[0])
    moves = data["moves"]
    obs = data["observations"]
    target_sha = data.get("answer_sha256")
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    best = (0, None)
    for perm in permutations(dirs):
        # Compute relative offsets of the walk
        dx = [0]
        dy = [0]
        for m in moves:
            ux, uy = perm[m]
            dx.append(dx[-1] + ux)
            dy.append(dy[-1] + uy)
        min_x, max_x = min(dx), max(dx)
        min_y, max_y = min(dy), max(dy)
        for y0 in range(-min_y, H - max_y):
            for x0 in range(-min_x, W - max_x):
                hits = 0
                for i, o in enumerate(obs):
                    if base[y0 + dy[i]][x0 + dx[i]] == o:
                        hits += 1
                if hits > best[0]:
                    best = (hits, (x0, y0, x0 + dx[-1], y0 + dy[-1]))
                    if hits >= len(obs) - 7:
                        x0_, y0_, x1_, y1_ = best[1]
                        ans = f"{x0_},{y0_}|{x1_},{y1_}"
                        if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                            return ans
    raise RuntimeError(f"Walking Survey failed (best hits={best[0]}/{len(obs)})")

# ------------------------------------------------------------------
# 67. Unwritten Parities (GF(2) linear system over missing cells)
# ------------------------------------------------------------------
def solve_unwritten_parities(data, text=""):
    import zlib as _zlib
    W = data["width"]
    N = W * W
    known = {int(k): int(v) for k, v in data["known"].items()}
    unknown = [i for i in range(N) if i not in known]
    uidx = {cell: i for i, cell in enumerate(unknown)}
    k = len(unknown)

    # Bigint Gaussian elimination over GF(2)
    pivs = {}
    for eq in data["parities"]:
        rhs = int(eq["parity"])
        row = 0
        for c in eq["cells"]:
            if c in known:
                rhs ^= known[c]
            else:
                row |= (1 << uidx[c])
        if rhs:
            row |= (1 << k)
        v = row
        for col in sorted(pivs.keys(), reverse=True):
            if (v >> col) & 1:
                v ^= pivs[col]
        if v == 0:
            continue
        low = (v & -v).bit_length() - 1
        assert low < k, "Inconsistent parity equation"
        for c2 in list(pivs.keys()):
            if (pivs[c2] >> low) & 1:
                pivs[c2] ^= v
        pivs[low] = v

    sol = [0] * k
    for col, rv in pivs.items():
        sol[col] = (rv >> k) & 1
    assert len(pivs) == k, f"Underdetermined GF(2): {len(pivs)}/{k}"
    grid = [known[i] if i in known else sol[uidx[i]] for i in range(N)]
    ans = "".join(str(b) for b in grid)
    assert (_zlib.crc32(ans.encode("ascii")) & 0xFFFFFFFF) == data["checksum"]
    return ans

# ------------------------------------------------------------------
# 68. Mosaic of Salt: Damaged Tesserae (7x7 rotated PPM jigsaw)
# ------------------------------------------------------------------
def solve_mosaic_of_salt_damaged_tesserae(files, text=""):
    import base64, io
    from PIL import Image

    card = files["mural-card.json"]
    N = card["size"]
    anchor = card["anchor"]
    thresh = card["threshold"]

    # Load all tiles as RGB uint8 arrays; extract 4 clockwise non-corner edges:
    # 0=top (left->right), 1=right (top->bottom), 2=bottom (right->left), 3=left (bottom->top)
    def get_edges(arr):
        top = arr[0, 1:-1, :].astype(np.int32)
        right = arr[1:-1, -1, :].astype(np.int32)
        bottom = arr[-1, -2:0:-1, :].astype(np.int32)
        left = arr[-2:0:-1, 0, :].astype(np.int32)
        return [top, right, bottom, left]

    tiles = {}
    for name, item in files.items():
        if not name.startswith("tiles/"):
            continue
        tid = name.split("/", 1)[1].rsplit(".", 1)[0]
        raw = base64.b64decode(item["base64"])
        arr = np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
        # For clockwise rotation k (0..3), np.rot90(arr, -k) rotates clockwise by 90*k degrees!
        orients = []
        darks = []
        for k in range(4):
            rot = np.rot90(arr, -k)
            es = get_edges(rot)
            orients.append(es)
            darks.append(tuple(bool(np.all(e <= 6)) for e in es))
        tiles[tid] = (orients, darks)

    tids = sorted(tiles.keys())
    # Precompute edge compatibility: can (tid1, k1) side s1 touch (tid2, k2) side s2?
    # Edge match distance = sum(abs(e1 - e2[::-1])) <= thresh
    # Index dark masks!
    # A cell (r, c) requires exact dark mask: (r==0, c==N-1, r==N-1, c==0)
    by_mask = defaultdict(list)
    for tid in tids:
        _, dks = tiles[tid]
        for k in range(4):
            by_mask[dks[k]].append((tid, k))

    # Build fast adjacency lookup: given left=(tid1, k1) right-edge (side 1), list matching (tid2, k2) with left-edge (side 3)
    # Only consider pairs where both orientations share valid interior edges (not dark).
    def compat(t1, k1, s1, t2, k2, s2):
        e1 = tiles[t1][0][k1][s1]
        e2 = tiles[t2][0][k2][s2][::-1]
        return int(np.sum(np.abs(e1 - e2))) <= thresh

    # Precompute right-match and down-match sets!
    # Filter to only candidates whose dark mask matches target cell type (speeds up by 10x!)
    # Actually precompute for all (t, k) -> list of compatible (t2, k2) to the right (s1=1, s2=3) and below (s1=2, s2=0)
    # Using vectorized numpy distances across all tile-edge arrays!
    states = [(tid, k) for tid in tids for k in range(4)]
    s_idx = {st: i for i, st in enumerate(states)}
    E_top = np.array([tiles[t][0][k][0].reshape(-1) for t, k in states], dtype=np.int32)
    E_right = np.array([tiles[t][0][k][1].reshape(-1) for t, k in states], dtype=np.int32)
    E_bot = np.array([tiles[t][0][k][2][::-1].reshape(-1) for t, k in states], dtype=np.int32)
    E_left = np.array([tiles[t][0][k][3][::-1].reshape(-1) for t, k in states], dtype=np.int32)
    # Wait: check reversal!
    # e1 = right (top->bot). e2 = left (bot->top). e2[::-1] is (top->bot)!
    # So E_right matches E_left[::-1] (already reversed above!).
    # e1 = bottom (right->left). e2 = top (left->right). e2[::-1] is (right->left), or e1[::-1] matches e2 (left->right)!
    # Above E_bot is already reversed (left->right), matching E_top (left->right)!

    right_ok = [set() for _ in range(len(states))]
    down_ok = [set() for _ in range(len(states))]
    for i in range(len(states)):
        dr = np.sum(np.abs(E_right[i][None, :] - E_left), axis=1)
        for j in np.where(dr <= thresh)[0]:
            if states[j][0] != states[i][0]:
                right_ok[i].add(int(j))
        dd = np.sum(np.abs(E_bot[i][None, :] - E_top), axis=1)
        for j in np.where(dd <= thresh)[0]:
            if states[j][0] != states[i][0]:
                down_ok[i].add(int(j))

    mask_cands = {m: [s_idx[st] for st in lst] for m, lst in by_mask.items()}
    # Fix top-left anchor tile!
    anchor_k = [k for k in range(4) if tiles[anchor][1][k] == (True, False, False, True)]
    assert len(anchor_k) == 1, f"Ambiguous anchor orientation: {anchor_k}"

    board = [[-1] * (N * N)][0]
    used = {anchor}
    board[0] = s_idx[(anchor, anchor_k[0])]

    order = [r * N + c for r in range(N) for c in range(N) if not (r == 0 and c == 0)]

    def dfs(pos):
        if pos == len(order):
            return True
        idx = order[pos]
        r, c = divmod(idx, N)
        m = (r == 0, c == N - 1, r == N - 1, c == 0)
        cands = mask_cands.get(m, [])
        if c > 0:
            left_set = right_ok[board[idx - 1]]
        else:
            left_set = None
        if r > 0:
            up_set = down_ok[board[idx - N]]
        else:
            up_set = None
        for st in cands:
            tid = states[st][0]
            if tid in used:
                continue
            if left_set is not None and st not in left_set:
                continue
            if up_set is not None and st not in up_set:
                continue
            used.add(tid)
            board[idx] = st
            if dfs(pos + 1):
                return True
            used.remove(tid)
        return False

    assert dfs(0), "Mosaic of Salt: no valid tiling found"
    return ",".join(f"{states[st][0]}:{states[st][1]}" for st in board)

# ------------------------------------------------------------------
# 69. Balanced Severance (min-cut graph bisection with quotas)
# ------------------------------------------------------------------
def solve_balanced_severance(data, text=""):
    n = data["vertices"]
    left_sz = data["left_size"]
    edges = data["edges"]
    quotas = data["quotas"]

    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"x_{i}") for i in range(n)]
    model.Add(x[0] == 1)
    model.Add(sum(x) == left_sz)
    for q in quotas:
        model.Add(sum(x[v] for v in q["vertices"]) == q["left_count"])

    cut_terms = []
    for ei, (u, v, w) in enumerate(edges):
        d = model.NewBoolVar(f"c_{ei}")
        model.Add(d >= x[u] - x[v])
        model.Add(d >= x[v] - x[u])
        cut_terms.append(w * d)

    cut_expr = sum(cut_terms)
    model.Minimize(cut_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Balanced Severance failed: {status}"
    opt = int(solver.ObjectiveValue())

    # Lex-smallest ascending left vertex vector: maximize x[0], x[1], ... sequentially!
    model.Add(cut_expr == opt)
    model.ClearObjective()
    left = []
    for i in range(n):
        model.Maximize(x[i])
        st = solver.Solve(model)
        assert st == cp_model.OPTIMAL
        v = int(solver.Value(x[i]))
        model.Add(x[i] == v)
        if v == 1:
            left.append(i)
    return f"{opt}|{','.join(str(v) for v in left)}"

# ------------------------------------------------------------------
# 70. Meridian Ash: Broken Datum (3 dihedral+scale frames + ranges)
# ------------------------------------------------------------------
def solve_meridian_ash_broken_datum(files, text=""):
    import random
    cp_data = files["control-points.json"]
    sv_data = files["surveys.json"]
    scales = cp_data["scales"]
    need_ties = cp_data["valid_per_frame"]
    need_ranges = sv_data["valid_ranges"]
    lim = sv_data["limit"]

    def sym_pt(x, y, idx):
        if idx == 0: return (x, y)
        if idx == 1: return (x, -y)
        if idx == 2: return (-x, y)
        if idx == 3: return (-x, -y)
        if idx == 4: return (y, x)
        if idx == 5: return (y, -x)
        if idx == 6: return (-y, x)
        return (-y, -x)

    by_frame = defaultdict(list)
    for t in cp_data["ties"]:
        by_frame[t["frame"]].append((t["id"], int(t["local"][0]), int(t["local"][1]), int(t["global"][0]), int(t["global"][1])))

    frame_tx = {}
    bad_cal = []
    for fr, pts in sorted(by_frame.items()):
        found = None
        for sym in range(8):
            for sc in scales:
                cnt = Counter()
                for _, lx, ly, gx, gy in pts:
                    rx, ry = sym_pt(lx, ly, sym)
                    cnt[(gx - sc * rx, gy - sc * ry)] += 1
                (tx, ty), hits = cnt.most_common(1)[0]
                if hits == need_ties:
                    found = (sym, sc, tx, ty)
                    break
            if found:
                break
        assert found is not None, f"Frame {fr} transform not found"
        sym, sc, tx, ty = found
        frame_tx[fr] = found
        for tid, lx, ly, gx, gy in pts:
            rx, ry = sym_pt(lx, ly, sym)
            if (sc * rx + tx, sc * ry + ty) != (gx, gy):
                bad_cal.append(tid)
    bad_cal.sort()

    granges = []
    for s in sv_data["stations"]:
        sym, sc, tx, ty = frame_tx[s["frame"]]
        rx, ry = sym_pt(int(s["local"][0]), int(s["local"][1]), sym)
        granges.append((s["id"], sc * rx + tx, sc * ry + ty, int(s["square_range"])))

    rng = random.Random(99)
    for _ in range(10000):
        (_, x1, y1, d1), (_, x2, y2, d2), (_, x3, y3, d3) = rng.sample(granges, 3)
        A1, B1 = 2 * (x2 - x1), 2 * (y2 - y1)
        C1 = d1 - d2 + x2 * x2 + y2 * y2 - x1 * x1 - y1 * y1
        A2, B2 = 2 * (x3 - x1), 2 * (y3 - y1)
        C2 = d1 - d3 + x3 * x3 + y3 * y3 - x1 * x1 - y1 * y1
        det = A1 * B2 - A2 * B1
        if det == 0:
            continue
        nx = C1 * B2 - C2 * B1
        ny = A1 * C2 - A2 * C1
        if nx % det != 0 or ny % det != 0:
            continue
        tx, ty = nx // det, ny // det
        if not (-lim <= tx <= lim and -lim <= ty <= lim):
            continue
        hits = sum(1 for _, gx, gy, d2r in granges if (tx - gx) ** 2 + (ty - gy) ** 2 == d2r)
        if hits == need_ranges:
            bad_ranges = sorted(rid for rid, gx, gy, d2r in granges if (tx - gx) ** 2 + (ty - gy) ** 2 != d2r)
            return f"{tx},{ty}|{','.join(bad_cal)}|{','.join(bad_ranges)}"
    raise RuntimeError("Meridian Ash: no genuine beacon found")

# ------------------------------------------------------------------
# 71. State Bus (direct Mealy transition inversion)
# ------------------------------------------------------------------
def solve_state_bus(data, text=""):
    rev = {}
    for st, inp, out, nxt in data["probes"]:
        rev[(st, out)] = (inp, nxt)
    cur = 0
    res = []
    for o in data["target"]:
        inp, nxt = rev[(cur, o)]
        res.append(str(inp))
        cur = nxt
    ans = "".join(res)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 77. Sealed Cargo (bin packing with conflicts, lex-smallest bins)
# ------------------------------------------------------------------
def solve_sealed_cargo(data, text=""):
    weights = data["weights"]
    cap = data["capacity"]
    incomp = data["incompatibilities"]
    n = len(weights)

    bad = [[False] * n for _ in range(n)]
    for u, v in incomp:
        bad[u][v] = bad[v][u] = True

    # Step 1: find minimum number of bins B via CP-SAT
    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{b}") for b in range(n)] for i in range(n)]
    used = [model.NewBoolVar(f"u_{b}") for b in range(n)]
    for i in range(n):
        model.AddExactlyOne(x[i])
    for b in range(n):
        model.Add(sum(weights[i] * x[i][b] for i in range(n)) <= cap * used[b])
        for i in range(n):
            model.Add(x[i][b] <= used[b])
        for i in range(n):
            for j in range(i + 1, n):
                if bad[i][j]:
                    model.Add(x[i][b] + x[j][b] <= 1)
    model.Minimize(sum(used))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    st = solver.Solve(model)
    assert st == cp_model.OPTIMAL
    B = int(solver.ObjectiveValue())

    # Step 2: find lex-smallest sorted-containers-sorted-lex packing into B bins
    # Exact DFS assigning bins in sorted order: bin[0] starts with min unused item;
    # Wait: remember [0] < [0, 1] < [0, 2] < [0, 10]!
    # So we build bin 0 completely (trying smaller completions FIRST, including closing early),
    # checking feasibility of remaining items into remaining B-1 bins via quick CP-SAT!
    def can_pack(rem_items, rem_bins):
        if not rem_items:
            return True
        if rem_bins == 0:
            return False
        if sum(weights[i] for i in rem_items) > rem_bins * cap:
            return False
        if rem_bins == 1:
            return (sum(weights[i] for i in rem_items) <= cap and
                    all(not bad[a][b] for idx_a, a in enumerate(rem_items) for b in rem_items[idx_a + 1 :]))
        m = cp_model.CpModel()
        xv = [[m.NewBoolVar(f"y_{i}_{b}") for b in range(rem_bins)] for i in range(len(rem_items))]
        for i in range(len(rem_items)):
            m.AddExactlyOne(xv[i])
        for b in range(rem_bins):
            m.Add(sum(weights[rem_items[i]] * xv[i][b] for i in range(len(rem_items))) <= cap)
            for i in range(len(rem_items)):
                for j in range(i + 1, len(rem_items)):
                    if bad[rem_items[i]][rem_items[j]]:
                        m.Add(xv[i][b] + xv[j][b] <= 1)
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = 5.0
        return s.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)

    def gen_bin_subsets(rem_items, first_item):
        # Yield all valid subsets containing first_item, in EXACT lexicographical order of sorted tuples!
        # For sorted tuple A, B starting with same prefix: shorter tuple (ending early) < longer tuple (adding next smallest item)!
        others = [i for i in rem_items if i > first_item]
        def rec(cur, cur_w, idx):
            yield tuple(cur)
            for k in range(idx, len(others)):
                it = others[k]
                if cur_w + weights[it] <= cap and all(not bad[x][it] for x in cur):
                    cur.append(it)
                    yield from rec(cur, cur_w + weights[it], k + 1)
                    cur.pop()
        yield from rec([first_item], weights[first_item], 0)

    def solve_lex(rem_items, rem_bins):
        if not rem_items:
            return []
        first = rem_items[0]
        for sub in gen_bin_subsets(rem_items, first):
            sub_set = set(sub)
            nxt_rem = [i for i in rem_items if i not in sub_set]
            if can_pack(nxt_rem, rem_bins - 1):
                rest = solve_lex(nxt_rem, rem_bins - 1)
                if rest is not None:
                    return [list(sub)] + rest
        return None

    bins = solve_lex(list(range(n)), B)
    assert bins is not None
    bins_str = ";".join(",".join(str(i) for i in b) for b in bins)
    return f"{B}|{bins_str}"

# ------------------------------------------------------------------
# 78. Ghost Instrument: Coupled Sensors (robust dual-sensor CP-SAT)
# ------------------------------------------------------------------
def solve_ghost_instrument_coupled_sensors(files, text=""):
    cal = files["calibration.json"]
    ins_a = files["instrument-a.json"]
    ins_b = files["instrument-b.json"]

    # Step 1: recover B permutation perm[b_idx] = canon_idx
    fpairs = cal["feature_pairs"]
    nf = len(fpairs[0]["canonical"])
    perm = []
    for b_idx in range(nf):
        best = (0, -1)
        for c_idx in range(nf):
            hits = sum(1 for row in fpairs if row["canonical"][c_idx] == row["sensor_b"][b_idx])
            if hits > best[0]:
                best = (hits, c_idx)
        perm.append(best[1])
    assert len(set(perm)) == nf
    # Map B features -> canonical order: b_canon[perm[b_idx]] = b_feats[b_idx]
    def b_to_canon(bf):
        out = [0] * nf
        for bi, ci in enumerate(perm):
            out[ci] = bf[bi]
        return out

    # Step 2: recover (gain, bias) from gain_calibration
    # floor((gain*level + bias) / q) * q == reading  <=>  reading <= gain*level + bias <= reading + q - 1
    q = cal["quantum"]
    g_cal = cal["gain_calibration"]
    g_need = len(g_cal) - cal["gain_faults"]
    b_lo, b_hi = cal["bias_bounds"]
    found_gb = None
    for gain in cal["gain_options"]:
        # Each point gives bias interval [reading - gain*level, reading + q - 1 - gain*level]
        # Sweep events to find max overlap bias!
        events = []
        for row in g_cal:
            lvl, rdg = row["level"], row["reading"]
            lo = max(b_lo, rdg - gain * lvl)
            hi = min(b_hi, rdg + q - 1 - gain * lvl)
            if lo <= hi:
                events.append((lo, 1))
                events.append((hi + 1, -1))
        events.sort()
        cur = 0
        best_b = (0, 0)
        for pos, delta in events:
            cur += delta
            if cur > best_b[0]:
                best_b = (cur, pos)
        if best_b[0] >= g_need:
            found_gb = (gain, best_b[1])
            break
    assert found_gb is not None, "Gain/bias recovery failed"
    gain, bias = found_gb

    # Step 3: jointly solve genuine model coefficients c[0..8] in [-27, 27]
    # Note: Instrument A has >50% alternate model, so enforce exact `need_a` and `need_b`!
    rows_a = ins_a["rows"]
    rows_b = ins_b["rows"]
    need_a = len(rows_a) - ins_a["bad_count"]
    need_b = len(rows_b) - ins_b["bad_count"]

    model = cp_model.CpModel()
    c = [model.NewIntVar(-27, 27, f"c_{i}") for i in range(nf + 1)]
    ok_a = [model.NewBoolVar(f"oa_{i}") for i in range(len(rows_a))]
    for i, r in enumerate(rows_a):
        fx = r["features"]
        model.Add(c[0] + sum(c[j + 1] * fx[j] for j in range(nf)) == r["reading"]).OnlyEnforceIf(ok_a[i])
    model.Add(sum(ok_a) >= need_a)

    ok_b = [model.NewBoolVar(f"ob_{i}") for i in range(len(rows_b))]
    for i, r in enumerate(rows_b):
        fx = b_to_canon(r["features"])
        rdg = r["reading"]
        expr = gain * (c[0] + sum(c[j + 1] * fx[j] for j in range(nf))) + bias
        model.Add(expr >= rdg).OnlyEnforceIf(ok_b[i])
        model.Add(expr <= rdg + q - 1).OnlyEnforceIf(ok_b[i])
    model.Add(sum(ok_b) >= need_b)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    solver.parameters.num_workers = 8
    st = solver.Solve(model)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Ghost Instrument failed: {st}"
    cv = [int(solver.Value(ci)) for ci in c]

    # Collect rejected A and B IDs
    bad_ids = []
    for r in rows_a:
        fx = r["features"]
        val = cv[0] + sum(cv[j + 1] * fx[j] for j in range(nf))
        if val != r["reading"]:
            bad_ids.append(r["id"])
    for r in rows_b:
        fx = b_to_canon(r["features"])
        val = gain * (cv[0] + sum(cv[j + 1] * fx[j] for j in range(nf))) + bias
        if not (r["reading"] <= val <= r["reading"] + q - 1):
            bad_ids.append(r["id"])
    bad_ids.sort()
    return f"{','.join(str(v) for v in cv)}|{','.join(str(v) for v in perm)}|{gain},{bias}|{','.join(bad_ids)}"


# ------------------------------------------------------------------
# 72. Matching Vault (5D signed axis permutation + offset + 1 fault)
# ------------------------------------------------------------------
def solve_matching_vault(files, text=""):
    left = files["left-register.json"]["records"]
    right_data = files["right-register.json"]
    right = right_data["records"]
    cal = right_data["calibration"]
    dim = len(cal[0][0])
    need_cal = len(cal) - right_data["calibration_faults"]
    need_sig = dim - right_data["record_faults_per_signature"]

    # For each right axis j, find (src_i, sign, offset) maximizing exact hits
    mapping = []
    for j in range(dim):
        best = (0, None)
        for i in range(dim):
            for sgn in (1, -1):
                cnt = Counter(rv[j] - sgn * lv[i] for lv, rv in cal)
                off, hits = cnt.most_common(1)[0]
                if hits > best[0]:
                    best = (hits, (i, sgn, off))
        assert best[0] >= need_cal, f"Axis {j}: only {best[0]}/{len(cal)} hits"
        mapping.append(best[1])

    def transform(lv):
        return [sgn * lv[i] + off for i, sgn, off in mapping]

    pairs = []
    used_r = set()
    for lrec in sorted(left, key=lambda r: r["id"]):
        tv = transform(lrec["signature"])
        hits = []
        for rrec in right:
            if rrec["id"] in used_r:
                continue
            eq = sum(1 for a, b in zip(tv, rrec["signature"]) if a == b)
            if eq >= need_sig:
                hits.append(rrec["id"])
        assert len(hits) == 1, f"Ambiguous match for {lrec['id']}: {hits}"
        used_r.add(hits[0])
        pairs.append(f"{lrec['id']}:{hits[0]}")
    return ",".join(pairs)

# ------------------------------------------------------------------
# 73. Composite Register (robust 6x6 affine map over F_p)
# ------------------------------------------------------------------
def solve_composite_register(data, text=""):
    import random
    from solvers import gf_rref
    p = data["p"]
    probes = data["probes"]
    targets = data["target"]
    n = len(probes[0][0])
    target_sha = data.get("answer_sha256")

    rng = random.Random(42)
    A_rows = []
    b_vec = []
    for j in range(n):
        best = None
        for _ in range(500):
            samp = rng.sample(probes, n + 1)
            M = [list(x) + [1, y[j] % p] for x, y in samp]
            R, pivs = gf_rref(M, p)
            if pivs != list(range(n + 1)):
                continue
            sol = [R[r][-1] for r in range(n + 1)]
            hits = sum(1 for x, y in probes if (sum(sol[i] * x[i] for i in range(n)) + sol[n]) % p == y[j] % p)
            if best is None or hits > best[0]:
                best = (hits, sol)
                if hits >= len(probes) - 5:
                    break
        assert best is not None and best[0] >= len(probes) - 5
        A_rows.append(best[1][:n])
        b_vec.append(best[1][n])

    # Invert A * x + b = y mod p for each target block
    raw = bytearray()
    for blk in targets:
        M = [A_rows[j] + [(blk[j] - b_vec[j]) % p] for j in range(n)]
        R, pivs = gf_rref(M, p)
        assert pivs == list(range(n))
        x = [R[r][-1] for r in range(n)]
        raw.extend(x)
    ans = bytes(raw).rstrip(b"\x00").decode("ascii")
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha
    return ans

# ------------------------------------------------------------------
# 74. Network Projection (recover permutation + adjacency matrix)
# ------------------------------------------------------------------
def solve_network_projection(data, text=""):
    nodes = data["nodes"]
    N = len(nodes)
    cal = data["label_calibration"]
    tests = data["probe_tests"]
    max_bad = data["max_corrupt_per_channel"]

    # Step 1: recover permutation perm[slot] = canon_idx
    perm = []
    for slot in range(N):
        best = (0, -1)
        for i in range(N):
            hits = sum(1 for inp, out in cal if inp[i] == out[slot])
            if hits > best[0]:
                best = (hits, i)
        perm.append(best[1])
    assert len(set(perm)) == N, "Permutation recovery failed"
    inv_perm = [0] * N
    for slot, ci in enumerate(perm):
        inv_perm[ci] = slot

    # Step 2: recover binary adjacency matrix via CP-SAT per node
    adj = [[0] * N for _ in range(N)]
    need = len(tests) - max_bad
    for u in range(N):
        slot = inv_perm[u]
        model = cp_model.CpModel()
        row = [model.NewBoolVar(f"a_{v}") if v != u else model.NewConstant(0) for v in range(N)]
        ok = [model.NewBoolVar(f"ok_{t}") for t in range(len(tests))]
        for t, item in enumerate(tests):
            inp, out = item["probe"], item["measured"]
            model.Add(sum(inp[v] * row[v] for v in range(N)) == out[slot]).OnlyEnforceIf(ok[t])
        model.Add(sum(ok) >= need)
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0
        st = solver.Solve(model)
        assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Node {u} failed"
        for v in range(N):
            adj[u][v] = int(solver.Value(row[v]))

    edges = []
    for u in range(N):
        for v in range(u + 1, N):
            assert adj[u][v] == adj[v][u], f"Asymmetric edge {u}-{v}"
            if adj[u][v] == 1:
                edges.append(f"{nodes[u]}>{nodes[v]}")
    edges.sort()
    return f"{','.join(edges)}|{','.join(str(i) for i in perm)}"

# ------------------------------------------------------------------
# 75. Prism Matrix (permuted affine map + chained blocks mod p)
# ------------------------------------------------------------------
def solve_prism_matrix(files, text=""):
    import random, zlib as _zlib
    from solvers import gf_rref

    cal = files["calibration.json"]
    cap = files["capture.json"]
    p = cal["modulus"]
    labels = cal["channel_labels"]
    N = len(labels[0]["canonical"])

    # Step 1: recover permutation perm[slot] = canon_idx
    perm = []
    for slot in range(N):
        best = (0, -1)
        for ci in range(N):
            hits = sum(1 for row in labels if row["canonical"][ci] == row["exported"][slot])
            if hits > best[0]:
                best = (hits, ci)
        perm.append(best[1])
    assert len(set(perm)) == N
    inv_perm = [0] * N
    for slot, ci in enumerate(perm):
        inv_perm[ci] = slot

    def unperm(v):
        return [v[inv_perm[ci]] for ci in range(N)]

    samples = [(s["id"], s["stimulus"], unperm(s["exported"])) for s in cal["samples"]]
    faults = cal["sample_faults"]
    need = len(samples) - faults

    # Step 2: RANSAC affine map A*x + b = y mod p (sample rows as a whole!)
    rng = random.Random(123)
    A_rows = None
    b_vec = None
    for _ in range(2000):
        samp = rng.sample(samples, N + 1)
        rows = []
        bs = []
        ok = True
        for j in range(N):
            M = [list(x) + [1, y[j] % p] for _, x, y in samp]
            R, pivs = gf_rref(M, p)
            if pivs != list(range(N + 1)):
                ok = False
                break
            sol = [R[r][-1] for r in range(N + 1)]
            rows.append(sol[:N])
            bs.append(sol[N])
        if not ok:
            continue
        hits = 0
        for _, x, y in samples:
            if all((sum(rows[j][i] * x[i] for i in range(N)) + bs[j]) % p == y[j] % p for j in range(N)):
                hits += 1
        if hits >= need:
            A_rows, b_vec = rows, bs
            break
    assert A_rows is not None, "Prism Matrix affine recovery failed"

    bad_ids = sorted(
        sid for sid, x, y in samples
        if not all((sum(A_rows[j][i] * x[i] for i in range(N)) + b_vec[j]) % p == y[j] % p for j in range(N))
    )

    # Step 3: decrypt chained blocks
    alpha = cap["alphabet"]
    prev = cap["initial_feedback"]
    chars = []
    for blk_exp in cap["blocks"]:
        y_canon = unperm(blk_exp)
        M = [A_rows[j] + [(y_canon[j] - b_vec[j]) % p] for j in range(N)]
        R, pivs = gf_rref(M, p)
        assert pivs == list(range(N))
        u = [R[r][-1] for r in range(N)]
        plain = [(u[j] - prev[j]) % p for j in range(N)]
        chars.extend(alpha[v] for v in plain)
        prev = y_canon
    msg = "".join(chars)
    assert (_zlib.crc32(msg.encode("ascii")) & 0xFFFFFFFF) == cap["crc32"], "Prism Matrix CRC mismatch"
    return f"{msg}|{','.join(bad_ids)}"

# ------------------------------------------------------------------
# 76. Feedback Cell (linear state update S' = a*S + b*in mod p)
# ------------------------------------------------------------------
def solve_feedback_cell(data, text=""):
    p = data["p"]
    probes = data["probes"]
    s1, i1, o1 = probes[0]
    s2, i2, o2 = probes[1]
    det = (s1 * i2 - i1 * s2) % p
    inv_det = pow(det, -1, p)
    a = ((o1 * i2 - i1 * o2) * inv_det) % p
    b = ((s1 * o2 - o1 * s2) * inv_det) % p
    for s, inp, out in probes:
        assert (a * s + b * inp) % p == out % p
    inv_a = pow(a, -1, p)
    cur = data["terminal"] % p
    for inp in reversed(data["inputs"]):
        cur = ((cur - b * inp) * inv_a) % p
    ans = str(cur)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 77. Sealed Cargo (bin packing with conflicts, lex-smallest bins)
# ------------------------------------------------------------------
def solve_sealed_cargo(data, text=""):
    weights = data["weights"]
    cap = data["capacity"]
    incomp = data["incompatibilities"]
    n = len(weights)

    bad = [[False] * n for _ in range(n)]
    for u, v in incomp:
        bad[u][v] = bad[v][u] = True

    # Step 1: find minimum number of bins B via CP-SAT
    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{b}") for b in range(n)] for i in range(n)]
    used = [model.NewBoolVar(f"u_{b}") for b in range(n)]
    for i in range(n):
        model.AddExactlyOne(x[i])
    for b in range(n):
        model.Add(sum(weights[i] * x[i][b] for i in range(n)) <= cap * used[b])
        for i in range(n):
            model.Add(x[i][b] <= used[b])
        for i in range(n):
            for j in range(i + 1, n):
                if bad[i][j]:
                    model.Add(x[i][b] + x[j][b] <= 1)
    model.Minimize(sum(used))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    st = solver.Solve(model)
    assert st == cp_model.OPTIMAL
    B = int(solver.ObjectiveValue())

    # Step 2: find lex-smallest sorted-containers-sorted-lex packing into B bins
    # Exact DFS assigning bins in sorted order: bin[0] starts with min unused item;
    # Wait: remember [0] < [0, 1] < [0, 2] < [0, 10]!
    # So we build bin 0 completely (trying smaller completions FIRST, including closing early),
    # checking feasibility of remaining items into remaining B-1 bins via quick CP-SAT!
    def can_pack(rem_items, rem_bins):
        if not rem_items:
            return True
        if rem_bins == 0:
            return False
        if sum(weights[i] for i in rem_items) > rem_bins * cap:
            return False
        if rem_bins == 1:
            return (sum(weights[i] for i in rem_items) <= cap and
                    all(not bad[a][b] for idx_a, a in enumerate(rem_items) for b in rem_items[idx_a + 1 :]))
        m = cp_model.CpModel()
        xv = [[m.NewBoolVar(f"y_{i}_{b}") for b in range(rem_bins)] for i in range(len(rem_items))]
        for i in range(len(rem_items)):
            m.AddExactlyOne(xv[i])
        for b in range(rem_bins):
            m.Add(sum(weights[rem_items[i]] * xv[i][b] for i in range(len(rem_items))) <= cap)
            for i in range(len(rem_items)):
                for j in range(i + 1, len(rem_items)):
                    if bad[rem_items[i]][rem_items[j]]:
                        m.Add(xv[i][b] + xv[j][b] <= 1)
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = 5.0
        return s.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)

    def gen_bin_subsets(rem_items, first_item):
        # Yield all valid subsets containing first_item, in EXACT lexicographical order of sorted tuples!
        # For sorted tuple A, B starting with same prefix: shorter tuple (ending early) < longer tuple (adding next smallest item)!
        others = [i for i in rem_items if i > first_item]
        def rec(cur, cur_w, idx):
            yield tuple(cur)
            for k in range(idx, len(others)):
                it = others[k]
                if cur_w + weights[it] <= cap and all(not bad[x][it] for x in cur):
                    cur.append(it)
                    yield from rec(cur, cur_w + weights[it], k + 1)
                    cur.pop()
        yield from rec([first_item], weights[first_item], 0)

    def solve_lex(rem_items, rem_bins):
        if not rem_items:
            return []
        first = rem_items[0]
        for sub in gen_bin_subsets(rem_items, first):
            sub_set = set(sub)
            nxt_rem = [i for i in rem_items if i not in sub_set]
            if can_pack(nxt_rem, rem_bins - 1):
                rest = solve_lex(nxt_rem, rem_bins - 1)
                if rest is not None:
                    return [list(sub)] + rest
        return None

    bins = solve_lex(list(range(n)), B)
    assert bins is not None
    bins_str = ";".join(",".join(str(i) for i in b) for b in bins)
    return f"{B}|{bins_str}"

# ------------------------------------------------------------------
# 78. Ghost Instrument: Coupled Sensors (robust dual-sensor CP-SAT)
# ------------------------------------------------------------------
def solve_ghost_instrument_coupled_sensors(files, text=""):
    cal = files["calibration.json"]
    ins_a = files["instrument-a.json"]
    ins_b = files["instrument-b.json"]

    # Step 1: recover B permutation perm[b_idx] = canon_idx
    fpairs = cal["feature_pairs"]
    nf = len(fpairs[0]["canonical"])
    perm = []
    for b_idx in range(nf):
        best = (0, -1)
        for c_idx in range(nf):
            hits = sum(1 for row in fpairs if row["canonical"][c_idx] == row["sensor_b"][b_idx])
            if hits > best[0]:
                best = (hits, c_idx)
        perm.append(best[1])
    assert len(set(perm)) == nf
    # Map B features -> canonical order: b_canon[perm[b_idx]] = b_feats[b_idx]
    def b_to_canon(bf):
        out = [0] * nf
        for bi, ci in enumerate(perm):
            out[ci] = bf[bi]
        return out

    # Step 2: recover (gain, bias) from gain_calibration
    # floor((gain*level + bias) / q) * q == reading  <=>  reading <= gain*level + bias <= reading + q - 1
    q = cal["quantum"]
    g_cal = cal["gain_calibration"]
    g_need = len(g_cal) - cal["gain_faults"]
    b_lo, b_hi = cal["bias_bounds"]
    found_gb = None
    for gain in cal["gain_options"]:
        # Each point gives bias interval [reading - gain*level, reading + q - 1 - gain*level]
        # Sweep events to find max overlap bias!
        events = []
        for row in g_cal:
            lvl, rdg = row["level"], row["reading"]
            lo = max(b_lo, rdg - gain * lvl)
            hi = min(b_hi, rdg + q - 1 - gain * lvl)
            if lo <= hi:
                events.append((lo, 1))
                events.append((hi + 1, -1))
        events.sort()
        cur = 0
        best_b = (0, 0)
        for pos, delta in events:
            cur += delta
            if cur > best_b[0]:
                best_b = (cur, pos)
        if best_b[0] >= g_need:
            found_gb = (gain, best_b[1])
            break
    assert found_gb is not None, "Gain/bias recovery failed"
    gain, bias = found_gb

    # Step 3: jointly solve genuine model coefficients c[0..8] in [-27, 27]
    # Note: Instrument A has >50% alternate model, so enforce exact `need_a` and `need_b`!
    rows_a = ins_a["rows"]
    rows_b = ins_b["rows"]
    need_a = len(rows_a) - ins_a["bad_count"]
    need_b = len(rows_b) - ins_b["bad_count"]

    model = cp_model.CpModel()
    c = [model.NewIntVar(-27, 27, f"c_{i}") for i in range(nf + 1)]
    ok_a = [model.NewBoolVar(f"oa_{i}") for i in range(len(rows_a))]
    for i, r in enumerate(rows_a):
        fx = r["features"]
        model.Add(c[0] + sum(c[j + 1] * fx[j] for j in range(nf)) == r["reading"]).OnlyEnforceIf(ok_a[i])
    model.Add(sum(ok_a) >= need_a)

    ok_b = [model.NewBoolVar(f"ob_{i}") for i in range(len(rows_b))]
    for i, r in enumerate(rows_b):
        fx = b_to_canon(r["features"])
        rdg = r["reading"]
        expr = gain * (c[0] + sum(c[j + 1] * fx[j] for j in range(nf))) + bias
        model.Add(expr >= rdg).OnlyEnforceIf(ok_b[i])
        model.Add(expr <= rdg + q - 1).OnlyEnforceIf(ok_b[i])
    model.Add(sum(ok_b) >= need_b)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    solver.parameters.num_workers = 8
    st = solver.Solve(model)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Ghost Instrument failed: {st}"
    cv = [int(solver.Value(ci)) for ci in c]

    # Collect rejected A and B IDs
    bad_ids = []
    for r in rows_a:
        fx = r["features"]
        val = cv[0] + sum(cv[j + 1] * fx[j] for j in range(nf))
        if val != r["reading"]:
            bad_ids.append(r["id"])
    for r in rows_b:
        fx = b_to_canon(r["features"])
        val = gain * (cv[0] + sum(cv[j + 1] * fx[j] for j in range(nf))) + bias
        if not (r["reading"] <= val <= r["reading"] + q - 1):
            bad_ids.append(r["id"])
    bad_ids.sort()
    return f"{','.join(str(v) for v in cv)}|{','.join(str(v) for v in perm)}|{gain},{bias}|{','.join(bad_ids)}"








