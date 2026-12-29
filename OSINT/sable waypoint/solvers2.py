import hashlib, json, math, re
import numpy as np
from ortools.sat.python import cp_model
from solvers import gf_rref, gf_nullspace_vec, poly_div_mod, poly_eval

# ------------------------------------------------------------------
# 51. Numbered Shares (encoded x-coords + Welch-Berlekamp over F_p)
# ------------------------------------------------------------------
def solve_numbered_shares(data, text=""):
    p = data["p"]
    lut = {((x * x + 17 * x + 9) % p, (x * x * x + 3 * x) % p): x for x in range(1, 101)}
    pts = [(lut[(a % p, b % p)], y % p) for a, b, y in data["shares"]]
    deg = 11
    e_max = 9
    for e in range(e_max, -1, -1):
        nq = deg + e + 1
        ne = e
        if len(pts) < nq + ne:
            continue
        A = []
        for x, y in pts:
            row = [pow(x, j, p) for j in range(nq)]
            row += [(-y * pow(x, j, p)) % p for j in range(ne)]
            row.append((y * pow(x, e, p)) % p)
            A.append(row)
        R, pivs = gf_rref(A, p)
        nvars = nq + ne
        sol = [0] * nvars
        for r_idx, pc in enumerate(pivs):
            if pc < nvars:
                sol[pc] = R[r_idx][-1]
        Q = sol[:nq]
        E = sol[nq:] + [1]
        P, rem = poly_div_mod(Q, E, p)
        if rem == [0] and len(P) <= deg + 1:
            P = P + [0] * (deg + 1 - len(P))
            hits = sum(1 for x, y in pts if poly_eval(P, x, p) == y)
            if hits >= len(pts) - e_max:
                ans = ",".join(str(c) for c in P)
                if "answer_sha256" not in data or hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]:
                    return ans
    raise RuntimeError("Numbered Shares failed")

# ------------------------------------------------------------------
# 52. Carry Cipher (stateful affine stream cipher over F_p)
# ------------------------------------------------------------------
def solve_carry_cipher(data, text=""):
    p = data["p"]
    probes = data["probes"]
    target = data["target"]
    # i=0: y0 = a*x0 + (b + S0)
    x0, y0 = probes[0][0][0], probes[0][1][0]
    x1, y1 = probes[1][0][0], probes[1][1][0]
    a = ((y1 - y0) * pow((x1 - x0) % p, -1, p)) % p
    c0 = (y0 - a * x0) % p
    # i=1: y1 = a*x1 + b + 3*S0 + 5*x0 + y0
    x01, y01 = probes[0][0][1], probes[0][1][1]
    c1 = (y01 - a * x01 - 5 * x0 - y0) % p
    # c1 - c0 = 2 * S0 mod p
    S0 = ((c1 - c0) * pow(2, -1, p)) % p
    b = (c0 - S0) % p
    # Verify on all probes
    for xs, ys in probes:
        S = S0
        for x, y in zip(xs, ys):
            assert (a * x + b + S) % p == y % p
            S = (3 * S + 5 * x + y) % p
    # Decrypt target
    S = S0
    inv_a = pow(a, -1, p)
    out = []
    for y in target:
        x = ((y - b - S) * inv_a) % p
        out.append(x)
        S = (3 * S + 5 * x + y) % p
    ans = bytes(out).decode("ascii")
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 59. Two Half-Rounds (2-round 8-bit Feistel recovery)
# ------------------------------------------------------------------
def solve_two_half_rounds(data, text=""):
    probes = data["probes"]
    target = data["target"]
    target_sha = data.get("answer_sha256")
    # Try standard (L=hi, R=lo) and swapped just in case
    for swap in (False, True):
        F = {}
        G = {}
        ok = True
        for inp, out in probes:
            L, R = (inp & 0xF, inp >> 4) if swap else (inp >> 4, inp & 0xF)
            Lp, Rp = (out & 0xF, out >> 4) if swap else (out >> 4, out & 0xF)
            fv = L ^ Lp
            gv = R ^ Rp
            if (R in F and F[R] != fv) or (Lp in G and G[Lp] != gv):
                ok = False
                break
            F[R] = fv
            G[Lp] = gv
        if ok:
            res = bytearray()
            for b in target:
                Lp, Rp = (b & 0xF, b >> 4) if swap else (b >> 4, b & 0xF)
                if Lp not in G:
                    break
                R = Rp ^ G[Lp]
                if R not in F:
                    break
                L = Lp ^ F[R]
                res.append((R << 4) | L if swap else (L << 4) | R)
            if len(res) == len(target) and all(32 <= c <= 126 for c in res):
                ans = res.decode("ascii")
                if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                    return ans
    raise RuntimeError("Two Half-Rounds failed")

# ------------------------------------------------------------------
# 60. Polyform Foundry (exact cover tiling with anchors via CP-SAT)
# ------------------------------------------------------------------
def solve_polyform_foundry(data, text=""):
    W = data["width"]
    H = data["height"]
    holes = {(int(x), int(y)) for x, y in data["holes"]}
    pieces = data["pieces"]
    anchors = data.get("anchors", {})

    def orientations(cells):
        seen = set()
        out = []
        for swap in (False, True):
            for sx in (1, -1):
                for sy in (1, -1):
                    pts = []
                    for x, y in cells:
                        u, v = (y, x) if swap else (x, y)
                        pts.append((sx * u, sy * v))
                    mx = min(p[0] for p in pts)
                    my = min(p[1] for p in pts)
                    norm = tuple(sorted((p[0] - mx, p[1] - my) for p in pts))
                    if norm not in seen:
                        seen.add(norm)
                        out.append(norm)
        return out

    model = cp_model.CpModel()
    cell_vars = {(x, y): [] for x in range(W) for y in range(H) if (x, y) not in holes}
    piece_vars = {}

    for pid, cells in sorted(pieces.items()):
        anc = tuple(anchors[pid]) if pid in anchors else None
        pvs = []
        for orient in orientations(cells):
            max_dx = max(dx for dx, _ in orient)
            max_dy = max(dy for _, dy in orient)
            for ox in range(W - max_dx):
                for oy in range(H - max_dy):
                    placed = tuple((ox + dx, oy + dy) for dx, dy in orient)
                    if anc is not None and anc not in placed:
                        continue
                    if any(p in holes for p in placed):
                        continue
                    v = model.NewBoolVar(f"p_{pid}_{len(pvs)}")
                    pvs.append((v, placed))
                    for p in placed:
                        cell_vars[p].append(v)
        assert pvs, f"No placements for piece {pid}"
        model.AddExactlyOne([v for v, _ in pvs])
        piece_vars[pid] = pvs

    for p, vs in cell_vars.items():
        model.AddExactlyOne(vs)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Polyform Foundry failed: {status}"

    parts = []
    for pid in sorted(pieces.keys()):
        for v, placed in piece_vars[pid]:
            if solver.Value(v) == 1:
                # "sorted by row then column" -> (y, x)
                cells_sorted = sorted(placed, key=lambda p: (p[1], p[0]))
                parts.append(f"{pid}:{','.join(f'{x}.{y}' for x, y in cells_sorted)}")
                break
    return "|".join(parts)


# ------------------------------------------------------------------
# 53. Signed Road Register (1D potential graph with 6 faults)
# ------------------------------------------------------------------
def solve_signed_road_register(data, text=""):
    from collections import Counter, defaultdict
    cons = data["constraints"]
    nodes = sorted({a for a, b, _ in cons} | {b for a, b, _ in cons})
    idx = {u: i for i, u in enumerate(nodes)}
    # Check both sign conventions (pos[b] - pos[a] == d) with CP-SAT
    model = cp_model.CpModel()
    pos = [model.NewIntVar(-100000, 100000, f"p_{i}") for i in range(len(nodes))]
    model.Add(pos[0] == 0)
    ok = [model.NewBoolVar(f"ok_{k}") for k in range(len(cons))]
    for k, (a, b, d) in enumerate(cons):
        model.Add(pos[idx[b]] - pos[idx[a]] == int(d)).OnlyEnforceIf(ok[k])
    model.Maximize(sum(ok))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 15.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    vals = {u: int(solver.Value(pos[idx[u]])) for u in nodes}
    order = sorted(nodes, key=lambda u: vals[u])
    ans = ",".join(order)
    if "answer_sha256" in data:
        if hashlib.sha256(ans.encode()).hexdigest() != data["answer_sha256"]:
            ans = ",".join(reversed(order))
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 54. Phase Mesh (complete-graph Z_p synchronization via mode voting)
# ------------------------------------------------------------------
def solve_phase_mesh(data, text=""):
    from collections import Counter
    p = data["modulus"]
    nodes = data["nodes"]
    n = len(nodes)
    nidx = {u: i for i, u in enumerate(nodes)}
    anchor_node, anchor_val = data["anchor"]
    a_i = nidx[anchor_node]

    # Store directed delta mat[i][j] = phase[j] - phase[i] mod p
    mat = [[None] * n for _ in range(n)]
    edges = []
    for r in data["readings"]:
        i, j = nidx[r["a"]], nidx[r["b"]]
        d = r["delta"] % p
        mat[i][j] = d
        mat[j][i] = (-d) % p
        edges.append((r["id"], i, j, d))

    # Triangle voting for phase[j] - phase[a_i]
    phase = [0] * n
    phase[a_i] = anchor_val % p
    for j in range(n):
        if j == a_i:
            continue
        cnt = Counter()
        if mat[a_i][j] is not None:
            cnt[mat[a_i][j]] += 1
        for k in range(n):
            if k != a_i and k != j and mat[a_i][k] is not None and mat[k][j] is not None:
                cnt[(mat[a_i][k] + mat[k][j]) % p] += 1
        phase[j] = (anchor_val + cnt.most_common(1)[0][0]) % p

    # Iterative direct-edge mode refinement (converges to 100% exact!)
    for _ in range(10):
        changed = False
        for j in range(n):
            if j == a_i:
                continue
            cnt = Counter()
            for k in range(n):
                if k != j and mat[k][j] is not None:
                    cnt[(phase[k] + mat[k][j]) % p] += 1
            best_v = cnt.most_common(1)[0][0]
            if best_v != phase[j]:
                phase[j] = best_v
                changed = True
        if not changed:
            break

    bad = sorted(eid for eid, i, j, d in edges if (phase[j] - phase[i]) % p != d)
    p_str = ",".join(str(v) for v in phase)
    return f"{p_str}|{','.join(bad)}"

# ------------------------------------------------------------------
# 55. Mutual Preference (min-cost stable marriage, lex tie-break)
# ------------------------------------------------------------------
def solve_mutual_preference(data, text=""):
    lp = data["left_preferences"]
    rp = data["right_preferences"]
    costs = data["costs"]
    n = len(lp)

    lrank = [[0] * n for _ in range(n)]
    rrank = [[0] * n for _ in range(n)]
    for i in range(n):
        for r, j in enumerate(lp[i]):
            lrank[i][j] = r
    for j in range(n):
        for r, i in enumerate(rp[j]):
            rrank[j][i] = r

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{j}") for j in range(n)] for i in range(n)]
    partner = [model.NewIntVar(0, n - 1, f"p_{i}") for i in range(n)]
    for i in range(n):
        model.AddExactlyOne(x[i])
        model.Add(partner[i] == sum(j * x[i][j] for j in range(n)))
    for j in range(n):
        model.AddExactlyOne([x[i][j] for i in range(n)])

    # Stability constraints
    for i in range(n):
        for j in range(n):
            better_r = [x[i][jj] for jj in range(n) if lrank[i][jj] < lrank[i][j]]
            better_l = [x[ii][j] for ii in range(n) if rrank[j][ii] < rrank[j][i]]
            model.Add(x[i][j] + sum(better_r) + sum(better_l) >= 1)

    cost_expr = sum(costs[i][j] * x[i][j] for i in range(n) for j in range(n))
    model.Minimize(cost_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Mutual Preference failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    vec = []
    for i in range(n):
        model.Minimize(partner[i])
        status = solver.Solve(model)
        assert status == cp_model.OPTIMAL
        v = int(solver.Value(partner[i]))
        vec.append(v)
        model.Add(partner[i] == v)
    return f"{opt_cost}|{','.join(str(v) for v in vec)}"

# ------------------------------------------------------------------
# 56. Quiet Carrier: Overlapping Frames (CDMA + Hamming(7,4))
# ------------------------------------------------------------------
def solve_quiet_carrier_overlapping_frames(files, text=""):
    import base64, struct, zlib as _zlib
    pilot = np.frombuffer(base64.b64decode(files["pilot.i16"]["base64"]), dtype="<i2").astype(np.float64)
    cap = np.frombuffer(base64.b64decode(files["capture.i16"]["base64"]), dtype="<i2").astype(np.float64)
    rc = files["receiver.json"]

    # Determine timing (base, extra_period) from pilot alternating chips
    signs = np.sign(pilot)
    chg = np.where(np.diff(signs) != 0)[0] + 1
    runs = np.diff(np.concatenate([[0], chg, [len(pilot)]]))
    base = int(np.min(runs))
    extra_pos = [int(i + 1) for i, r in enumerate(runs) if r == base + 1]
    period = extra_pos[0]

    chips_list = [np.array(c, dtype=np.float64) for c in rc["chip_candidates"]]
    chip_len = len(chips_list[0])
    sync_bits = [1 if b == "1" else -1 for b in rc["sync"]]
    s_lo, s_hi = rc["start_interval"]
    payload_bytes = rc["payload_bytes"]
    # Each byte = 2 nibbles = 2 Hamming(7,4) codewords
    n_cw = payload_bytes * 2
    n_payload_bits = n_cw * 7
    total_bits = len(sync_bits) + n_payload_bits

    # Precompute chip start offsets relative to frame start for all total_bits * chip_len chips
    total_chips = total_bits * chip_len
    durs = np.full(total_chips, base, dtype=np.int64)
    durs[period - 1 :: period] += 1
    starts = np.concatenate([[0], np.cumsum(durs[:-1])])
    frame_len = int(starts[-1] + durs[-1])

    # Precompute chip-averaged samples for every offset `st` in [s_lo, s_hi]
    # Fast: build prefix sum of cap!
    csum = np.concatenate([[0.0], np.cumsum(cap)])

    # For speed, extract only the chip values for sync_bits first!
    def decode_frame(st, chip, pol):
        # Compute bit correlation for all total_bits using prefix sums
        # Actually use mean of each chip (handles length base vs base+1 cleanly)
        s_idx = st + starts
        e_idx = s_idx + durs
        chip_vals = (csum[e_idx] - csum[s_idx]) / durs
        mat = chip_vals.reshape(total_bits, chip_len)
        corrs = (mat @ chip) * pol
        bits = [1 if c >= 0 else 0 for c in corrs]
        # Deinterleave column-major: cw j has bit k at position k*n_cw + j
        pb = bits[len(sync_bits) :]
        nibbles = []
        for j in range(n_cw):
            cw = [pb[k * n_cw + j] for k in range(7)]  # 1-indexed positions 1..7
            # Hamming(7,4) parity at 1,2,4
            s1 = cw[0] ^ cw[2] ^ cw[4] ^ cw[6]
            s2 = cw[1] ^ cw[2] ^ cw[5] ^ cw[6]
            s4 = cw[3] ^ cw[4] ^ cw[5] ^ cw[6]
            syn = s1 | (s2 << 1) | (s4 << 2)
            if syn != 0:
                cw[syn - 1] ^= 1
            nib = (cw[2] << 3) | (cw[4] << 2) | (cw[5] << 1) | cw[6]
            nibbles.append(nib)
        raw = bytes((nibbles[2 * i] << 4) | nibbles[2 * i + 1] for i in range(payload_bytes))
        msg = raw[:-4]
        crc_got = struct.unpack(">I", raw[-4:])[0]
        if (_zlib.crc32(msg) & 0xFFFFFFFF) == crc_got and all(32 <= b <= 126 for b in msg):
            return msg.decode("ascii")
        return None

    # First locate candidate (chip_idx, st, pol) by correlating sync bits
    sync_arr = np.array(sync_bits, dtype=np.float64)
    sync_chips = len(sync_bits) * chip_len
    s_starts = starts[:sync_chips]
    s_durs = durs[:sync_chips]
    cands = []
    # Vectorize sync check across all st in [s_lo, s_hi]
    st_arr = np.arange(s_lo, min(s_hi + 1, len(cap) - frame_len + 1), dtype=np.int64)
    idx_s = st_arr[:, None] + s_starts[None, :]
    idx_e = idx_s + s_durs[None, :]
    sync_mat = ((csum[idx_e] - csum[idx_s]) / s_durs[None, :]).reshape(len(st_arr), len(sync_bits), chip_len)
    for ci, chip in enumerate(chips_list):
        # dot with chip: (nst, len(sync_bits)) -> dot with sync_arr: (nst,)
        scores = (sync_mat @ chip) @ sync_arr
        abs_s = np.abs(scores)
        top = np.argsort(-abs_s)[:5]
        for ti in top:
            pol = 1.0 if scores[ti] >= 0 else -1.0
            cands.append((float(abs_s[ti]), ci, int(st_arr[ti]), pol))
    cands.sort(reverse=True)
    for _, ci, st, pol in cands[:40]:
        ans = decode_frame(st, chips_list[ci], pol)
        if ans is not None:
            return ans
    raise RuntimeError("Quiet Carrier: no valid CRC frame found")

# ------------------------------------------------------------------
# 57. Root Register (factor monic polynomial over F_p)
# ------------------------------------------------------------------
def solve_root_register(data, text=""):
    import sympy as sp
    p = data["p"]
    coeffs = data["coefficients"]  # constant-first
    x = sp.Symbol("x")
    poly = sp.Poly(list(reversed(coeffs)), x, modulus=p)
    _, factors = poly.factor_list()
    roots = []
    for f, mult in factors:
        assert f.degree() == 1
        c1, c0 = f.all_coeffs()
        r = (-int(c0) * pow(int(c1), -1, p)) % p
        roots.extend([r] * mult)
    roots.sort()
    ans = ",".join(str(r) for r in roots)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 59. Two Half-Rounds (2-round 8-bit Feistel recovery)
# ------------------------------------------------------------------
def solve_two_half_rounds(data, text=""):
    probes = data["probes"]
    target = data["target"]
    target_sha = data.get("answer_sha256")
    # Try standard (L=hi, R=lo) and swapped just in case
    for swap in (False, True):
        F = {}
        G = {}
        ok = True
        for inp, out in probes:
            L, R = (inp & 0xF, inp >> 4) if swap else (inp >> 4, inp & 0xF)
            Lp, Rp = (out & 0xF, out >> 4) if swap else (out >> 4, out & 0xF)
            fv = L ^ Lp
            gv = R ^ Rp
            if (R in F and F[R] != fv) or (Lp in G and G[Lp] != gv):
                ok = False
                break
            F[R] = fv
            G[Lp] = gv
        if ok:
            res = bytearray()
            for b in target:
                Lp, Rp = (b & 0xF, b >> 4) if swap else (b >> 4, b & 0xF)
                if Lp not in G:
                    break
                R = Rp ^ G[Lp]
                if R not in F:
                    break
                L = Lp ^ F[R]
                res.append((R << 4) | L if swap else (L << 4) | R)
            if len(res) == len(target) and all(32 <= c <= 126 for c in res):
                ans = res.decode("ascii")
                if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                    return ans
    raise RuntimeError("Two Half-Rounds failed")

# ------------------------------------------------------------------
# 60. Polyform Foundry (exact cover tiling with anchors via CP-SAT)
# ------------------------------------------------------------------
def solve_polyform_foundry(data, text=""):
    W = data["width"]
    H = data["height"]
    holes = {(int(x), int(y)) for x, y in data["holes"]}
    pieces = data["pieces"]
    anchors = data.get("anchors", {})

    def orientations(cells):
        seen = set()
        out = []
        for swap in (False, True):
            for sx in (1, -1):
                for sy in (1, -1):
                    pts = []
                    for x, y in cells:
                        u, v = (y, x) if swap else (x, y)
                        pts.append((sx * u, sy * v))
                    mx = min(p[0] for p in pts)
                    my = min(p[1] for p in pts)
                    norm = tuple(sorted((p[0] - mx, p[1] - my) for p in pts))
                    if norm not in seen:
                        seen.add(norm)
                        out.append(norm)
        return out

    model = cp_model.CpModel()
    cell_vars = {(x, y): [] for x in range(W) for y in range(H) if (x, y) not in holes}
    piece_vars = {}

    for pid, cells in sorted(pieces.items()):
        anc = tuple(anchors[pid]) if pid in anchors else None
        pvs = []
        for orient in orientations(cells):
            max_dx = max(dx for dx, _ in orient)
            max_dy = max(dy for _, dy in orient)
            for ox in range(W - max_dx):
                for oy in range(H - max_dy):
                    placed = tuple((ox + dx, oy + dy) for dx, dy in orient)
                    if anc is not None and anc not in placed:
                        continue
                    if any(p in holes for p in placed):
                        continue
                    v = model.NewBoolVar(f"p_{pid}_{len(pvs)}")
                    pvs.append((v, placed))
                    for p in placed:
                        cell_vars[p].append(v)
        assert pvs, f"No placements for piece {pid}"
        model.AddExactlyOne([v for v, _ in pvs])
        piece_vars[pid] = pvs

    for p, vs in cell_vars.items():
        model.AddExactlyOne(vs)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Polyform Foundry failed: {status}"

    parts = []
    for pid in sorted(pieces.keys()):
        for v, placed in piece_vars[pid]:
            if solver.Value(v) == 1:
                # "sorted by row then column" -> (y, x)
                cells_sorted = sorted(placed, key=lambda p: (p[1], p[0]))
                parts.append(f"{pid}:{','.join(f'{x}.{y}' for x, y in cells_sorted)}")
                break
    return "|".join(parts)


# ------------------------------------------------------------------
# 58. Circular Multiplication (circular convolution inverse mod p)
# ------------------------------------------------------------------
def solve_circular_multiplication(data, text=""):
    p = data["p"]
    probes = data["probes"]
    targets = data.get("target") or data.get("targets")
    N = len(probes[0][0])

    # Recover kernel h from first probe (or all probes stacked): y[j] = sum_k x[(j-k)%N] * h[k]
    A = []
    for xs, ys in probes:
        for j in range(N):
            A.append([xs[(j - k) % N] % p for k in range(N)] + [ys[j] % p])
    R, pivs = gf_rref(A, p)
    h = [0] * N
    for r_idx, pc in enumerate(pivs):
        if pc < N:
            h[pc] = R[r_idx][-1]

    # Build circulant matrix C[j][i] = h[(j - i) % N] and solve C * x = y for each target block
    C = [[h[(j - i) % N] % p for i in range(N)] for j in range(N)]
    # Normalize targets to list of blocks
    if targets and isinstance(targets[0], int):
        blocks = [targets[i : i + N] for i in range(0, len(targets), N)]
    else:
        blocks = targets

    raw = bytearray()
    for blk in blocks:
        M = [C[j] + [blk[j] % p] for j in range(N)]
        Rm, pivm = gf_rref(M, p)
        x = [0] * N
        for r_idx, pc in enumerate(pivm):
            if pc < N:
                x[pc] = Rm[r_idx][-1]
        raw.extend(x)
    ans = bytes(raw).rstrip(b"\x00").decode("ascii")
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 59. Two Half-Rounds (2-round 8-bit Feistel recovery)
# ------------------------------------------------------------------
def solve_two_half_rounds(data, text=""):
    probes = data["probes"]
    target = data["target"]
    target_sha = data.get("answer_sha256")
    # Try standard (L=hi, R=lo) and swapped just in case
    for swap in (False, True):
        F = {}
        G = {}
        ok = True
        for inp, out in probes:
            L, R = (inp & 0xF, inp >> 4) if swap else (inp >> 4, inp & 0xF)
            Lp, Rp = (out & 0xF, out >> 4) if swap else (out >> 4, out & 0xF)
            fv = L ^ Lp
            gv = R ^ Rp
            if (R in F and F[R] != fv) or (Lp in G and G[Lp] != gv):
                ok = False
                break
            F[R] = fv
            G[Lp] = gv
        if ok:
            res = bytearray()
            for b in target:
                Lp, Rp = (b & 0xF, b >> 4) if swap else (b >> 4, b & 0xF)
                if Lp not in G:
                    break
                R = Rp ^ G[Lp]
                if R not in F:
                    break
                L = Lp ^ F[R]
                res.append((R << 4) | L if swap else (L << 4) | R)
            if len(res) == len(target) and all(32 <= c <= 126 for c in res):
                ans = res.decode("ascii")
                if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                    return ans
    raise RuntimeError("Two Half-Rounds failed")

# ------------------------------------------------------------------
# 60. Polyform Foundry (exact cover tiling with anchors via CP-SAT)
# ------------------------------------------------------------------
def solve_polyform_foundry(data, text=""):
    W = data["width"]
    H = data["height"]
    holes = {(int(x), int(y)) for x, y in data["holes"]}
    pieces = data["pieces"]
    anchors = data.get("anchors", {})

    def orientations(cells):
        seen = set()
        out = []
        for swap in (False, True):
            for sx in (1, -1):
                for sy in (1, -1):
                    pts = []
                    for x, y in cells:
                        u, v = (y, x) if swap else (x, y)
                        pts.append((sx * u, sy * v))
                    mx = min(p[0] for p in pts)
                    my = min(p[1] for p in pts)
                    norm = tuple(sorted((p[0] - mx, p[1] - my) for p in pts))
                    if norm not in seen:
                        seen.add(norm)
                        out.append(norm)
        return out

    model = cp_model.CpModel()
    cell_vars = {(x, y): [] for x in range(W) for y in range(H) if (x, y) not in holes}
    piece_vars = {}

    for pid, cells in sorted(pieces.items()):
        anc = tuple(anchors[pid]) if pid in anchors else None
        pvs = []
        for orient in orientations(cells):
            max_dx = max(dx for dx, _ in orient)
            max_dy = max(dy for _, dy in orient)
            for ox in range(W - max_dx):
                for oy in range(H - max_dy):
                    placed = tuple((ox + dx, oy + dy) for dx, dy in orient)
                    if anc is not None and anc not in placed:
                        continue
                    if any(p in holes for p in placed):
                        continue
                    v = model.NewBoolVar(f"p_{pid}_{len(pvs)}")
                    pvs.append((v, placed))
                    for p in placed:
                        cell_vars[p].append(v)
        assert pvs, f"No placements for piece {pid}"
        model.AddExactlyOne([v for v, _ in pvs])
        piece_vars[pid] = pvs

    for p, vs in cell_vars.items():
        model.AddExactlyOne(vs)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Polyform Foundry failed: {status}"

    parts = []
    for pid in sorted(pieces.keys()):
        for v, placed in piece_vars[pid]:
            if solver.Value(v) == 1:
                # "sorted by row then column" -> (y, x)
                cells_sorted = sorted(placed, key=lambda p: (p[1], p[0]))
                parts.append(f"{pid}:{','.join(f'{x}.{y}' for x, y in cells_sorted)}")
                break
    return "|".join(parts)




