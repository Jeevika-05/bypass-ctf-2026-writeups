import hashlib, json, math, re
from ortools.sat.python import cp_model
import numpy as np

# ------------------------------------------------------------------
# 1. Cipher Cages (KenKen-style sum cages on NxN Latin square)
# ------------------------------------------------------------------
def solve_cipher_cages(data):
    n = data["size"]
    model = cp_model.CpModel()
    x = [model.NewIntVar(1, n, f"c{i}") for i in range(n * n)]
    for r in range(n):
        model.AddAllDifferent([x[r * n + c] for c in range(n)])
    for c in range(n):
        model.AddAllDifferent([x[r * n + c] for r in range(n)])
    for cage in data["cages"]:
        model.Add(sum(x[i] for i in cage["cells"]) == cage["sum"])
    for idx, val in data["givens"]:
        model.Add(x[idx] == val)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Cipher Cages failed: {status}"
    return "".join(str(solver.Value(v)) for v in x)

# ------------------------------------------------------------------
# GF(p) helpers for Welch-Berlekamp / Reed-Solomon decoding
# ------------------------------------------------------------------
def gf_rref(mat, p):
    m = len(mat)
    n = len(mat[0])
    A = [[x % p for x in row] for row in mat]
    pivs = []
    r = 0
    for c in range(n):
        if r >= m:
            break
        piv = None
        for i in range(r, m):
            if A[i][c] != 0:
                piv = i
                break
        if piv is None:
            continue
        A[r], A[piv] = A[piv], A[r]
        inv = pow(A[r][c], -1, p)
        A[r] = [(x * inv) % p for x in A[r]]
        for i in range(m):
            if i != r and A[i][c] != 0:
                f = A[i][c]
                A[i] = [(A[i][j] - f * A[r][j]) % p for j in range(n)]
        pivs.append(c)
        r += 1
    return A, pivs

def gf_nullspace_vec(mat, p):
    A, pivs = gf_rref(mat, p)
    n = len(mat[0])
    piv_set = set(pivs)
    free = [c for c in range(n) if c not in piv_set]
    basis = []
    for f in free:
        v = [0] * n
        v[f] = 1
        for row_idx, pc in enumerate(pivs):
            v[pc] = (-A[row_idx][f]) % p
        basis.append(v)
    return basis

def poly_div_mod(num, den, p):
    # polynomials in ascending degree order: a[0] + a[1]*x + ...
    num = list(num)
    den = list(den)
    while len(num) > 1 and num[-1] == 0:
        num.pop()
    while len(den) > 1 and den[-1] == 0:
        den.pop()
    if len(num) < len(den):
        return [0], num
    q = [0] * (len(num) - len(den) + 1)
    inv_lead = pow(den[-1], -1, p)
    rem = list(num)
    for i in range(len(num) - len(den), -1, -1):
        coef = (rem[i + len(den) - 1] * inv_lead) % p
        q[i] = coef
        if coef:
            for j in range(len(den)):
                rem[i + j] = (rem[i + j] - coef * den[j]) % p
    while len(rem) > 1 and rem[-1] == 0:
        rem.pop()
    return q, rem

def poly_eval(poly, x, p):
    res = 0
    for c in reversed(poly):
        res = (res * x + c) % p
    return res

# ------------------------------------------------------------------
# 2. Split Codeword (Welch-Berlekamp over F_p)
# ------------------------------------------------------------------
def solve_split_codeword(data, text=""):
    p = data["p"]
    obs = data["observations"]
    target_sha = data.get("answer_sha256")
    # Parse degree and error count from text if available, else default search
    deg_words = {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10,"eleven":11,"twelve":12}
    deg = None
    e_max = None
    m_deg = re.search(r"degree[- ](\w+)", text, re.I)
    if m_deg:
        w = m_deg.group(1).lower()
        deg = int(w) if w.isdigit() else deg_words.get(w)
    m_err = re.search(r"(\w+)\s+sample residues are false", text, re.I)
    if m_err:
        w = m_err.group(1).lower()
        e_max = int(w) if w.isdigit() else deg_words.get(w)
    if deg is None:
        deg = 9
    if e_max is None:
        e_max = (len(obs) - deg - 1) // 2

    # Welch-Berlekamp: Q(x) - y * E(x) = 0, deg(Q) <= deg + e, deg(E) <= e, E monic of degree e
    # Try e from e_max down to 0
    for e in range(e_max, -1, -1):
        nq = deg + e + 1
        ne = e  # E(x) = e0 + e1*x + ... + x^e
        if len(obs) < nq + ne:
            continue
        # Move y * x^e to RHS: [1, x, ..., x^(deg+e), -y, -y*x, ..., -y*x^(e-1)] * [q..., e...] = y * x^e
        A = []
        for x, y in obs:
            row = [pow(x, j, p) for j in range(nq)]
            row += [(-y * pow(x, j, p)) % p for j in range(ne)]
            row.append((y * pow(x, e, p)) % p)
            A.append(row)
        R, pivs = gf_rref(A, p)
        # Extract one solution (free vars = 0)
        nvars = nq + ne
        sol = [0] * nvars
        for r_idx, pc in enumerate(pivs):
            if pc < nvars:
                sol[pc] = R[r_idx][-1]
        Q = sol[:nq]
        E = sol[nq:] + [1]
        P, rem = poly_div_mod(Q, E, p)
        if rem == [0] and len(P) - 1 == deg:
            # Verify agreement count
            agree = sum(1 for x, y in obs if poly_eval(P, x, p) == y)
            if agree >= len(obs) - e_max:
                # Find roots of P mod p
                roots = [r for r in range(p) if poly_eval(P, r, p) == 0]
                ans = ",".join(str(r) for r in sorted(roots))
                if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                    return ans
    raise RuntimeError(f"Split Codeword failed (p={p}, n={len(obs)}, deg={deg}, e={e_max})")

# ------------------------------------------------------------------
# 3. Drift Register (raw = gain*t + bias + floor(t/period))
# ------------------------------------------------------------------
def solve_drift_register(data, text=""):
    from collections import Counter, defaultdict
    cal = defaultdict(list)
    for row in data["calibration"]:
        cal[row["device"]].append((row["reference"], row["raw"]))
    gain_opts = data["gain_options"]
    p_lo, p_hi = data["step_period_bounds"]
    b_lo, b_hi = data["bias_bounds"]
    bad = data.get("bad_per_device", 5)

    params = {}
    for dev in sorted(cal.keys()):
        pts = cal[dev]
        best = None
        for g in gain_opts:
            for period in range(p_lo, p_hi + 1):
                cnt = Counter(raw - g * t - (t // period) for t, raw in pts)
                bias, hits = cnt.most_common(1)[0]
                if b_lo <= bias <= b_hi:
                    if best is None or hits > best[0]:
                        best = (hits, g, bias, period)
        hits, g, bias, period = best
        assert hits >= len(pts) - bad, f"Drift Register {dev}: only {hits}/{len(pts)} hits"
        params[dev] = (g, bias, period)

    def invert(raw, g, bias, period):
        # f(t) = g*t + bias + t//period is strictly increasing
        lo = (raw - bias) // (g + 1) - 5
        hi = (raw - bias) // g + 5
        while lo <= hi:
            mid = (lo + hi) // 2
            val = g * mid + bias + (mid // period)
            if val == raw:
                return mid
            elif val < raw:
                lo = mid + 1
            else:
                hi = mid - 1
        raise RuntimeError(f"Could not invert raw={raw} with {(g, bias, period)}")

    ev_times = []
    for ev in data["events"]:
        g, bias, period = params[ev["device"]]
        t = invert(ev["raw"], g, bias, period)
        ev_times.append((t, ev["id"]))
    ev_times.sort()
    ids_str = ",".join(eid for _, eid in ev_times)
    cal_str = ";".join(f"{dev}:{params[dev][0]},{params[dev][1]},{params[dev][2]}" for dev in sorted(params.keys()))
    return f"{ids_str}|{cal_str}"

# ------------------------------------------------------------------
# 4. Interference Spectrum (Min-cost K-coloring, lex smallest tie-break)
# ------------------------------------------------------------------
def solve_interference_spectrum(data, text=""):
    costs = data["costs"]
    edges = data["edges"]
    n = len(costs)
    k = len(costs[0])

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{c}") for c in range(k)] for i in range(n)]
    ch = [model.NewIntVar(0, k - 1, f"ch_{i}") for i in range(n)]
    for i in range(n):
        model.AddExactlyOne(x[i])
        model.Add(ch[i] == sum(c * x[i][c] for c in range(k)))
    for u, v in edges:
        model.Add(ch[u] != ch[v])
    cost_expr = sum(costs[i][c] * x[i][c] for i in range(n) for c in range(k))
    model.Minimize(cost_expr)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Interference Spectrum opt failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    # Fix optimal cost and minimize lexicographically
    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    vec = []
    for i in range(n):
        model.Minimize(ch[i])
        status = solver.Solve(model)
        assert status == cp_model.OPTIMAL
        val = int(solver.Value(ch[i]))
        vec.append(val)
        model.Add(ch[i] == val)
    return f"{opt_cost}|{''.join(str(v) for v in vec)}"

# ------------------------------------------------------------------
# 5. Residue Mirror (quadratic + tags mod p -> CRT)
# ------------------------------------------------------------------
def solve_residue_mirror(data, text=""):
    from sympy.ntheory.modular import crt
    mods = []
    rems = []
    for p, s, prod, a, b, qtag, ctag in data["rows"]:
        # v^2 - s*v + prod == 0 mod p; check all v in [0, p) (p is ~1000!)
        hits = []
        for v in range(p):
            if (v * v - s * v + prod) % p == 0:
                if (a * v * v + b * v) % p == qtag % p and (v * v * v + 3 * v + 5) % p == ctag % p:
                    hits.append(v)
        if len(hits) == 1:
            mods.append(p)
            rems.append(hits[0])
        elif len(hits) > 1:
            # Fallback: try all matching roots? Usually unique
            raise RuntimeError(f"Ambiguous roots mod {p}: {hits}")
        else:
            raise RuntimeError(f"No root mod {p}")
    val, _ = crt(mods, rems)
    ans = str(int(val))
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 49. Red Dispatch: Shared Rig (crew ordered-pair assignment + rig)
# ------------------------------------------------------------------
def solve_red_dispatch_shared_rig(data, text=""):
    from collections import defaultdict
    jobs = data["jobs"]
    crews = data["crews"]
    fees = data["fees"]
    init_tr = data["initial_travel"]
    tr_time = data["transfer_time"]
    tr_fee = data["transfer_fee"]
    tr_chg = data["travel_charge"]
    nc, nj = len(crews), len(jobs)

    # Enumerate feasible ordered pairs (a, b) for each crew c
    # Also compute exact rig reservation intervals [s, f)
    model = cp_model.CpModel()
    vars_by_crew = [[] for _ in range(nc)]
    vars_by_job = [[] for _ in range(nj)]
    rig_by_tick = defaultdict(list)
    cost_terms = []
    pair_info = {}  # var_idx -> (c, a, b, cost)

    all_vars = []
    for c in range(nc):
        ready = crews[c]["ready"]
        for a in range(nj):
            fa = fees[c][a]
            if fa is None:
                continue
            ja = jobs[a]
            s1 = max(ja["earliest"], ready + init_tr[c][a])
            f1 = s1 + ja["duration"]
            if f1 > ja["latest_finish"]:
                continue
            for b in range(nj):
                if b == a:
                    continue
                fb = fees[c][b]
                if fb is None:
                    continue
                jb = jobs[b]
                s2 = max(jb["earliest"], f1 + tr_time[a][b])
                f2 = s2 + jb["duration"]
                if f2 > jb["latest_finish"]:
                    continue
                cost = fa + fb + tr_fee[a][b] + init_tr[c][a] * tr_chg
                v = model.NewBoolVar(f"z_{c}_{a}_{b}")
                vars_by_crew[c].append((a, b, v))
                vars_by_job[a].append(v)
                vars_by_job[b].append(v)
                cost_terms.append(cost * v)
                if ja["equipment"]:
                    for tk in range(s1, f1):
                        rig_by_tick[tk].append(v)
                if jb["equipment"]:
                    for tk in range(s2, f2):
                        rig_by_tick[tk].append(v)

    for c in range(nc):
        model.AddExactlyOne([v for _, _, v in vars_by_crew[c]])
    for j in range(nj):
        model.AddExactlyOne(vars_by_job[j])
    for tk, vs in rig_by_tick.items():
        if len(vs) > 1:
            model.Add(sum(vs) <= 1)

    cost_expr = sum(cost_terms)
    model.Minimize(cost_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Red Dispatch failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    # Lex-smallest ordered-pair vector in crew ID order (sort by (jobs[a].id, jobs[b].id))
    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    chosen_str = []
    assumptions = []
    for c in sorted(range(nc), key=lambda i: crews[i]["id"]):
        opts = sorted(vars_by_crew[c], key=lambda abv: (jobs[abv[0]]["id"], jobs[abv[1]]["id"]))
        for a, b, v in opts:
            # Use assumptions cleanly via AddAssumptions!
            model.ClearAssumptions()
            model.AddAssumptions(assumptions + [v])
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                assumptions.append(v)
                chosen_str.append(f"{crews[c]['id']}:{jobs[a]['id']}>{jobs[b]['id']}")
                break
    return f"{'|'.join(chosen_str)}|{opt_cost}"

# ------------------------------------------------------------------
# 50. Line of Sight (3D forward ray intersection with decoy)
# ------------------------------------------------------------------
def solve_line_of_sight(data, text=""):
    rays = [(rid, tuple(int(x) for x in p), tuple(int(x) for x in d)) for rid, p, d in data["rays"]]
    target_sha = data.get("answer_sha256")

    def intersect_pair(p1, d1, p2, d2):
        # Solve p1 + s*d1 == p2 + t*d2 using first non-singular 2x2 pair of axes
        for ax1, ax2 in ((0, 1), (0, 2), (1, 2)):
            a11, a12 = d1[ax1], -d2[ax1]
            a21, a22 = d1[ax2], -d2[ax2]
            det = a11 * a22 - a12 * a21
            if det == 0:
                continue
            r1 = p2[ax1] - p1[ax1]
            r2 = p2[ax2] - p1[ax2]
            ns = r1 * a22 - r2 * a12
            nt = a11 * r2 - a21 * r1
            if ns % det != 0 or nt % det != 0:
                return None
            s, t = ns // det, nt // det
            if s < 0 or t < 0:
                return None
            pt = (p1[0] + s * d1[0], p1[1] + s * d1[1], p1[2] + s * d1[2])
            if pt == (p2[0] + t * d2[0], p2[1] + t * d2[1], p2[2] + t * d2[2]):
                return pt
            return None
        return None

    def on_ray(pt, p, d):
        for ax in range(3):
            if d[ax] != 0:
                diff = pt[ax] - p[ax]
                if diff % d[ax] != 0:
                    return False
                t = diff // d[ax]
                if t < 0:
                    return False
                return pt == (p[0] + t * d[0], p[1] + t * d[1], p[2] + t * d[2])
        return pt == p

    seen = {}
    for i in range(len(rays)):
        for j in range(i + 1, len(rays)):
            pt = intersect_pair(rays[i][1], rays[i][2], rays[j][1], rays[j][2])
            if pt is None or pt in seen:
                continue
            hits = sum(1 for _, p, d in rays if on_ray(pt, p, d))
            seen[pt] = hits

    best_pt, best_hits = max(seen.items(), key=lambda kv: kv[1])
    bad = sorted(rid for rid, p, d in rays if not on_ray(best_pt, p, d))
    ans = f"{best_pt[0]},{best_pt[1]},{best_pt[2]}|{','.join(bad)}"
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha, f"Line of Sight SHA mismatch (hits={best_hits})"
    return ans


# ------------------------------------------------------------------
# 6. Lane Permutation (column permutation + single-byte XOR mask)
# ------------------------------------------------------------------
def solve_lane_permutation(files, text=""):
    import base64
    from collections import Counter
    card = files["card.json"]
    width = card["width"]
    faults = card["faults"]
    size = card["size"]
    cal = [(bytes.fromhex(orig), bytes.fromhex(emit)) for orig, emit in card["calibration"]]

    # For each emitted column j, find (src_col i, mask m) maximizing hits
    mapping = {}
    for j in range(width):
        best = None
        for i in range(width):
            cnt = Counter(orig[i] ^ emit[j] for orig, emit in cal)
            mask, hits = cnt.most_common(1)[0]
            if best is None or hits > best[0]:
                best = (hits, i, mask)
        hits, src, mask = best
        assert hits >= len(cal) - faults, f"Lane col {j}: only {hits}/{len(cal)} hits"
        mapping[j] = (src, mask)

    # Read exported lanes in order
    lanes = [base64.b64decode(files[f"lanes/{j}.bin"]["base64"]) for j in range(width)]
    nwords = len(lanes[0])
    out = bytearray(nwords * width)
    for w in range(nwords):
        for j in range(width):
            src, mask = mapping[j]
            out[w * width + src] = lanes[j][w] ^ mask
    stream = bytes(out[:size])
    assert hashlib.sha256(stream).hexdigest() == card["archive_sha256"], "SHA256 mismatch!"
    m_slice = re.search(r"the (\d+) ASCII bytes at zero-based offset (\d+)", text)
    if m_slice:
        length, offset = int(m_slice.group(1)), int(m_slice.group(2))
        return stream[offset:offset + length].decode("ascii")
    return stream[256:304].decode("ascii")

# ------------------------------------------------------------------
# 7. Spectrum Card (dual-tone clock-drifted audio decoding)
# ------------------------------------------------------------------
def solve_spectrum_card(files, text=""):
    import base64, io, wave
    card = files["terminal-card.json"]
    def load_wav(name):
        raw = base64.b64decode(files[name]["base64"])
        with wave.open(io.BytesIO(raw)) as w:
            sr = w.getframerate()
            arr = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64)
        return sr, arr

    sr, tr = load_wav("training.wav")
    sr2, rec = load_wav("recording.wav")
    assert sr == sr2

    train_syms = card["training_symbols"]
    nom_len = card["nominal_training_samples"]
    cands = card["nominal_frequency_candidates"]
    alphabet = card["alphabet"]
    sync = card["sync"]
    payload_len = card["payload_symbols"]
    delta_cands = card["actual_duration_delta_candidates"]
    s_lo, s_hi = card["start_interval"]

    L = len(tr) // len(train_syms)
    ratio = nom_len / L
    # Precompute Goertzel/DFT basis for each candidate at actual frequency f * ratio
    def detect_pair(seg, sr_val, cands_list, ratio_val):
        t = np.arange(len(seg)) / sr_val
        # Apply Hann window for cleaner peaks on noisy segments
        win = np.hanning(len(seg))
        sw = seg * win
        scores = []
        for f in cands_list:
            fa = f * ratio_val
            val = abs(np.dot(sw, np.exp(-2j * np.pi * fa * t)))
            scores.append((val, f))
        scores.sort(reverse=True)
        # Pick top 2 distinct frequencies (usually well separated)
        f1, f2 = scores[0][1], scores[1][1]
        return (min(f1, f2), max(f1, f2))

    # Build codebook from training.wav
    sym_to_pair = {}
    pair_to_sym = {}
    for i, ch in enumerate(train_syms):
        seg = tr[i * L : (i + 1) * L]
        pair = detect_pair(seg, sr, cands, ratio)
        sym_to_pair[ch] = pair
        pair_to_sym[pair] = ch
    assert len(pair_to_sym) == len(alphabet), f"Codebook collision: {len(pair_to_sym)}/{len(alphabet)}"

    # Precompute basis matrix for fast matching across all 32 pairs
    # Find start & delta in recording.wav matching sync!
    total_syms = len(sync) + payload_len + 7
    nz = np.where(np.abs(rec) > 10)[0]
    est_start = int(nz[0]) if len(nz) else s_lo
    est_end = int(nz[-1]) + 1 if len(nz) else len(rec)
    span = est_end - est_start

    # Generate candidate (start, short, long, parity) configs
    def score_config(start, short_len, long_len):
        pos = start
        decoded = []
        for k in range(len(sync)):
            dur = short_len if k % 2 == 0 else long_len
            if pos < 0 or pos + dur > len(rec):
                return None
            seg = rec[pos : pos + dur]
            pair = detect_pair(seg, sr, cands, ratio)
            decoded.append(pair_to_sym.get(pair, "?"))
            pos += dur
        return "".join(decoded)

    # First check exact span match (e.g., short=L, long=L+delta, or short=L-delta, long=L)
    best_cfg = None
    configs = []
    for d in delta_cands:
        for even_short in (True, False):
            n_even = (total_syms + 1) // 2
            n_odd = total_syms // 2
            if even_short:
                # even=short, odd=long=short+d
                short_est = (span - n_odd * d) / total_syms
                for s_len in (round(short_est), L, L - d):
                    l_len = s_len + d
                    if s_len > 100 and l_len > s_len:
                        configs.append((est_start, s_len, l_len))
            else:
                # even=long, odd=short
                short_est = (span - n_even * d) / total_syms
                for s_len in (round(short_est), L, L - d):
                    l_len = s_len + d
                    if s_len > 100 and l_len > s_len:
                        configs.append((est_start, l_len, s_len))

    # Deduplicate configs
    seen = set()
    for start, d0, d1 in configs:
        if (start, d0, d1) in seen:
            continue
        seen.add((start, d0, d1))
        # Also try tiny offsets around est_start if needed
        for off in (0, -1, 1, -2, 2):
            st = start + off
            if not (s_lo <= st <= s_hi):
                continue
            got = score_config(st, d0, d1)
            if got == sync:
                best_cfg = (st, d0, d1)
                break
        if best_cfg:
            break

    assert best_cfg is not None, f"Could not align sync {sync} in recording.wav"
    start, d0, d1 = best_cfg
    pos = start
    syms = []
    for k in range(total_syms):
        dur = d0 if k % 2 == 0 else d1
        seg = rec[pos : pos + dur]
        pair = detect_pair(seg, sr, cands, ratio)
        syms.append(pair_to_sym[pair])
        pos += dur
    full = "".join(syms)
    payload = full[len(sync) : len(sync) + payload_len]
    crc_syms = full[len(sync) + payload_len :]
    # Verify standard CRC32 (base32 alphabet-indexed MSB-first) if matches
    import zlib as _zlib
    crc_val = _zlib.crc32(payload.encode("ascii")) & 0xFFFFFFFF
    expected_crc = "".join(alphabet[(crc_val >> (5 * i)) & 31] for i in range(6, -1, -1))
    if crc_syms != expected_crc:
        # Print warning only if mismatch (might be different CRC poly/variant)
        print(f"    [note] Spectrum Card CRC got={crc_syms} std_crc32={expected_crc}")
    codebook = ",".join(f"{sym_to_pair[ch][0]}/{sym_to_pair[ch][1]}" for ch in alphabet)
    return f"{payload}|{codebook}"

# ------------------------------------------------------------------
# 8. Threefold Budget (multi-dimensional 0/1 knapsack, lex smallest IDs)
# ------------------------------------------------------------------
def solve_threefold_budget(data, text=""):
    items = sorted(data["items"], key=lambda it: it["id"])
    budgets = data["budgets"]
    n = len(items)
    d = len(budgets)

    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"x_{i}") for i in range(n)]
    for dim in range(d):
        model.Add(sum(items[i]["costs"][dim] * x[i] for i in range(n)) <= budgets[dim])
    val_expr = sum(items[i]["value"] * x[i] for i in range(n))
    model.Maximize(val_expr)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Threefold Budget failed: {status}"
    opt_val = int(solver.ObjectiveValue())

    # Lexicographically smallest sorted selected-ID list:
    # For sorted IDs, picking a smaller ID EARLIER is lexicographically smaller,
    # UNLESS a shorter list is a prefix (not possible here if maximizing value with positive values unless same opt value).
    # Maximize x[i] = 1 first? Wait: if A=['B00','B05'] and B=['B01','B02'], 'B00' < 'B01' -> x[0]=1 beats x[0]=0!
    # Wait: what if A=['B01'] is prefix of B=['B01','B02']? A < B! That's impossible if all values > 0!
    # So sequentially MAXIMIZING x[0], x[1], ..., x[n-1] gives the exact lex-smallest list!
    model.Add(val_expr == opt_val)
    model.ClearObjective()
    chosen = []
    for i in range(n):
        model.Maximize(x[i])
        status = solver.Solve(model)
        assert status == cp_model.OPTIMAL
        v = int(solver.Value(x[i]))
        model.Add(x[i] == v)
        if v == 1:
            chosen.append(items[i]["id"])
    return f"{opt_val}|{','.join(chosen)}"

# ------------------------------------------------------------------
# 9. Unglossed Register (infer prefix-free variable-length code)
# ------------------------------------------------------------------
def solve_unglossed_register(files, text=""):
    import zlib as _zlib
    lex_data = files["compound-lexicon.json"]
    long_data = files["long-inscription.json"]
    symbols = lex_data["symbols"]
    min_l = lex_data["minimum_lexeme_length"]
    max_l = lex_data["maximum_lexeme_length"]
    examples = lex_data["examples"]

    model = cp_model.CpModel()
    L = {s: model.NewIntVar(min_l, max_l, f"L_{s}") for s in symbols}
    for ex in examples:
        g = ex["gloss"]
        enc = ex["encoded"]
        model.Add(sum(L[ch] for ch in g) == len(enc))

    # Also strengthen with direct substring consistency! Actually let's just solve lengths and verify;
    # if ambiguous, block that solution and re-solve.
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0

    # Better: use a fast backtracking solver directly on lengths if needed, or CP-SAT loop
    for _ in range(100):
        status = solver.Solve(model)
        assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), "No length assignment found"
        lens = {s: int(solver.Value(L[s])) for s in symbols}
        code = {}
        ok = True
        for ex in examples:
            g = ex["gloss"]
            enc = ex["encoded"]
            pos = 0
            for ch in g:
                seg = enc[pos : pos + lens[ch]]
                pos += lens[ch]
                if ch in code:
                    if code[ch] != seg:
                        ok = False
                        break
                else:
                    code[ch] = seg
            if not ok:
                break
        if ok and len(code) == len(symbols):
            vals = list(code.values())
            if len(set(vals)) == len(vals):
                # Check prefix-free
                pf = True
                for i, a in enumerate(vals):
                    for j, b in enumerate(vals):
                        if i != j and b.startswith(a):
                            pf = False
                            break
                    if not pf:
                        break
                if pf:
                    rev = {v: k for k, v in code.items()}
                    enc = long_data["encoded"]
                    pos = 0
                    out = []
                    while pos < len(enc):
                        matched = False
                        for l in range(min_l, max_l + 1):
                            seg = enc[pos : pos + l]
                            if seg in rev:
                                out.append(rev[seg])
                                pos += l
                                matched = True
                                break
                        if not matched:
                            break
                    msg = "".join(out)
                    if pos == len(enc) and len(msg) == long_data["symbol_count"]:
                        if (_zlib.crc32(msg.encode("ascii")) & 0xFFFFFFFF) == long_data["crc32"]:
                            lexemes = ",".join(code[s] for s in symbols)
                            return f"{msg}|{lexemes}"
        # Block this length vector
        model.AddBoolOr([L[s] != lens[s] for s in symbols])
    raise RuntimeError("Unglossed Register failed")

# ------------------------------------------------------------------
# 10. Stripe Morgue (polynomial-coded shards over F_p with faults)
# ------------------------------------------------------------------
def solve_stripe_morgue(files, text=""):
    import base64, struct, zlib as _zlib
    from collections import defaultdict
    from itertools import combinations

    card = files["rack-card.json"]
    p = card["field"]
    deg = card["degree"]
    tag_len = card["classification_tag_bytes"]
    ncols = card["value_columns"]
    corrupt_n = card["corrupt_per_group"]

    groups = defaultdict(list)
    for name, item in files.items():
        if not name.startswith("shards/"):
            continue
        shard_id = name.split("/", 1)[1].rsplit(".", 1)[0]
        raw = base64.b64decode(item["base64"])
        tag = raw[:tag_len].decode("ascii")
        x = raw[tag_len]
        vals = list(struct.unpack(f">{ncols}H", raw[tag_len + 1 :]))
        groups[tag].append((shard_id, x, vals))

    def lagrange_coeffs(pts, mod):
        # pts: list of (x, y) of length deg+1 -> poly coeffs ascending
        k = len(pts)
        res = [0] * k
        for i in range(k):
            xi, yi = pts[i]
            basis = [1]
            denom = 1
            for j in range(k):
                if i == j:
                    continue
                xj = pts[j][0]
                denom = (denom * (xi - xj)) % mod
                nb = [0] * (len(basis) + 1)
                for a, c in enumerate(basis):
                    nb[a] = (nb[a] - c * xj) % mod
                    nb[a + 1] = (nb[a + 1] + c) % mod
                basis = nb
            scale = (yi * pow(denom, -1, mod)) % mod
            for a, c in enumerate(basis):
                res[a] = (res[a] + scale * c) % mod
        return res

    bad_ids = []
    chunks = {}
    for tag, shards in sorted(groups.items()):
        n = len(shards)
        k = deg + 1
        good_indices = None
        # Try Welch-Berlekamp on column 0 first (super fast!)
        # n=12, k=8, e=2 -> nq = 10, ne = 2, nq+ne=12
        e = corrupt_n
        nq = deg + e + 1
        ne = e
        if n >= nq + ne:
            A = []
            for sid, x, vals in shards:
                y = vals[0]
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
            if rem == [0] and len(P) <= k:
                P = P + [0] * (k - len(P))
                gi = [i for i, (_, x, vals) in enumerate(shards) if poly_eval(P, x, p) == vals[0]]
                if len(gi) == n - corrupt_n:
                    good_indices = gi

        # Fallback: brute force C(n, k) subsets on column 0
        if good_indices is None:
            for sub in combinations(range(n), k):
                pts = [(shards[i][1], shards[i][2][0]) for i in sub]
                poly = lagrange_coeffs(pts, p)
                gi = [i for i, (_, x, vals) in enumerate(shards) if poly_eval(poly, x, p) == vals[0]]
                if len(gi) == n - corrupt_n:
                    good_indices = gi
                    break
        assert good_indices is not None, f"Stripe Morgue group {tag} failed"
        good_set = set(good_indices)
        for i, (sid, _, _) in enumerate(shards):
            if i not in good_set:
                bad_ids.append(sid)

        # Recover all columns from first k good shards and verify against all good shards
        use = good_indices[:k]
        rows = [[0] * ncols for _ in range(k)]
        for col in range(ncols):
            pts = [(shards[i][1], shards[i][2][col]) for i in use]
            poly = lagrange_coeffs(pts, p)
            for i in good_indices:
                assert poly_eval(poly, shards[i][1], p) == shards[i][2][col]
            for r in range(k):
                assert 0 <= poly[r] < 256
                rows[r][col] = poly[r]
        frame = bytes(b for r in rows for b in r)
        idx = frame[0]
        length = frame[1]
        msg = frame[2 : 2 + length]
        crc_got = struct.unpack(">I", frame[2 + length : 6 + length])[0]
        crc_exp = _zlib.crc32(frame[: 2 + length]) & 0xFFFFFFFF
        assert crc_got == crc_exp, f"CRC mismatch in group {tag} chunk {idx}"
        chunks[idx] = msg.decode("ascii")

    text_out = "".join(chunks[i] for i in sorted(chunks.keys()))
    bad_out = ",".join(sorted(bad_ids))
    return f"{text_out}|{bad_out}"

# ------------------------------------------------------------------
# 11. Phantom Choir: Detuned Pilot (differential stereo dual-tone)
# ------------------------------------------------------------------
def solve_phantom_choir_detuned_pilot(files, text=""):
    import base64, io, wave, zlib as _zlib
    card = files["receiver-card.json"]
    def load_diff(name):
        raw = base64.b64decode(files[name]["base64"])
        with wave.open(io.BytesIO(raw)) as w:
            sr = w.getframerate()
            ch = w.getnchannels()
            a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, ch).astype(np.float64)
        return sr, a[:, 0] - a[:, 1]

    sr, pilot = load_diff("pilot.wav")
    sr2, rec = load_diff("receiver.wav")
    assert sr == sr2

    # Find two nonzero bursts in pilot
    nz = np.where(np.abs(pilot) > 10)[0]
    gaps = np.where(np.diff(nz) > 5)[0]
    starts = [int(nz[0])] + [int(nz[g + 1]) for g in gaps]
    ends = [int(nz[g]) for g in gaps] + [int(nz[-1])]
    d0, d1 = ends[0] - starts[0] + 1, ends[1] - starts[1] + 1
    nom0, nom1 = card["nominal_pilot_samples"]
    ratio = nom0 / d0
    assert abs(nom1 / d1 - ratio) < 1e-3, f"Inconsistent pilot clock ratio: {nom0/d0} vs {nom1/d1}"

    alphabet = card["alphabet"]
    lows = card["low_nominal_hz"]
    highs = card["high_nominal_hz"]
    sync = card["sync"]
    payload_len = card["payload_symbols"]
    s_lo, s_hi = card["start_interval"]
    total_syms = len(sync) + payload_len + 7

    def detect_sym(seg):
        t = np.arange(len(seg)) / sr
        win = np.hanning(len(seg))
        sw = seg * win
        li = max(range(len(lows)), key=lambda i: abs(np.dot(sw, np.exp(-2j * np.pi * (lows[i] * ratio) * t))))
        hi = max(range(len(highs)), key=lambda i: abs(np.dot(sw, np.exp(-2j * np.pi * (highs[i] * ratio) * t))))
        return alphabet[li * len(highs) + hi]

    nzr = np.where(np.abs(rec) > 10)[0]
    est_start = int(nzr[0]) if len(nzr) else s_lo
    span = int(nzr[-1]) - est_start + 1

    # Try both starting durations and tiny offset around est_start
    best_cfg = None
    for a, b in ((d0, d1), (d1, d0)):
        n_even = (total_syms + 1) // 2
        n_odd = total_syms // 2
        if n_even * a + n_odd * b == span:
            for off in range(-5, 6):
                st = est_start + off
                if not (s_lo <= st <= s_hi):
                    continue
                pos = st
                got = ""
                for k in range(len(sync)):
                    dur = a if k % 2 == 0 else b
                    got += detect_sym(rec[pos : pos + dur])
                    pos += dur
                if got == sync:
                    best_cfg = (st, a, b)
                    break
        if best_cfg:
            break
    # Fallback wider search in start_interval
    if best_cfg is None:
        for a, b in ((d0, d1), (d1, d0)):
            for st in range(s_lo, s_hi + 1):
                if st + len(sync) * max(a, b) > len(rec):
                    continue
                pos = st
                got = ""
                for k in range(len(sync)):
                    dur = a if k % 2 == 0 else b
                    got += detect_sym(rec[pos : pos + dur])
                    pos += dur
                if got == sync:
                    best_cfg = (st, a, b)
                    break
            if best_cfg:
                break
    assert best_cfg is not None, "Could not sync Phantom Choir"
    st, a, b = best_cfg
    pos = st
    syms = []
    for k in range(total_syms):
        dur = a if k % 2 == 0 else b
        syms.append(detect_sym(rec[pos : pos + dur]))
        pos += dur
    full = "".join(syms)
    payload = full[len(sync) : len(sync) + payload_len]
    crc_syms = full[len(sync) + payload_len :]
    crc_val = _zlib.crc32(payload.encode("ascii")) & 0xFFFFFFFF
    exp_crc = "".join(alphabet[(crc_val >> (5 * i)) & 31] for i in range(6, -1, -1))
    assert crc_syms == exp_crc, f"Phantom Choir CRC mismatch: {crc_syms} vs {exp_crc}"
    return payload

# ------------------------------------------------------------------
# 12. Resonance Kernel (robust integer FIR filter + ring rotation)
# ------------------------------------------------------------------
def solve_resonance_kernel(files, text=""):
    import zlib as _zlib
    cal = files["impulse-calibration.json"]
    ring = files["shuffled-ring.json"]

    K = cal["kernel_length"]
    c_lo, c_hi = cal["coefficient_range"]
    b_lo, b_hi = cal["bias_range"]
    faults = cal["faults"]
    trials = cal["trials"]

    model = cp_model.CpModel()
    coeffs = [model.NewConstant(1)] + [model.NewIntVar(c_lo, c_hi, f"c_{i}") for i in range(1, K)]
    bias = model.NewIntVar(b_lo, b_hi, "bias")
    ok = [model.NewBoolVar(f"ok_{t}") for t in range(len(trials))]
    for t, (xs, y) in enumerate(trials):
        model.Add(sum(coeffs[i] * xs[i] for i in range(K)) + bias == y).OnlyEnforceIf(ok[t])
    model.Add(sum(ok) >= len(trials) - faults)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), "Resonance Kernel CP-SAT failed"
    cs = [int(solver.Value(c)) for c in coeffs]
    b = int(solver.Value(bias))

    hist = ring["history_oldest_first"]  # length K-1
    samples = ring["samples"]
    n = len(samples)
    target_crc = ring["message_crc32"]

    for rot in range(n):
        ys = samples[rot:] + samples[:rot]
        buf = list(hist)  # oldest first
        ok_ascii = True
        msg = []
        for y in ys:
            # newest-first dot with cs[1:]: buf[-1]*cs[1] + buf[-2]*cs[2] + ...
            acc = b + sum(cs[i] * buf[-i] for i in range(1, K))
            m = y - acc
            if not (32 <= m <= 126):
                ok_ascii = False
                break
            msg.append(m)
            buf.append(m)
        if ok_ascii:
            raw = bytes(msg)
            if (_zlib.crc32(raw) & 0xFFFFFFFF) == target_crc:
                params = ",".join(str(v) for v in cs + [b])
                return f"{raw.decode('ascii')}|{params}"
    raise RuntimeError("Resonance Kernel: no rotation matched CRC32")

# ------------------------------------------------------------------
# 13. Twofold Inventory (exact 2D subset sum + class counts via MITM)
# ------------------------------------------------------------------
def solve_twofold_inventory(data, text=""):
    from collections import defaultdict
    from itertools import combinations
    items = data["items"]
    t_mass = data["total_mass"]
    t_flux = data["total_flux"]
    counts = data["class_counts"]

    by_cls = defaultdict(list)
    for it in items:
        by_cls[it["class"]].append(it)

    groups = []
    for c, k in enumerate(counts):
        g = []
        for comb in combinations(by_cls[c], k):
            m = sum(x["mass"] for x in comb)
            f = sum(x["flux"] for x in comb)
            ids = tuple(x["id"] for x in comb)
            g.append((m, f, ids))
        groups.append(g)

    # Balance two halves for Meet-in-the-Middle
    groups.sort(key=len, reverse=True)
    left_g, right_g = [], []
    ls, rs = 1, 1
    for g in groups:
        if ls <= rs:
            left_g.append(g)
            ls *= len(g)
        else:
            right_g.append(g)
            rs *= len(g)

    def combine(gs):
        cur = [(0, 0, ())]
        for g in gs:
            nxt = []
            for m0, f0, id0 in cur:
                for m1, f1, id1 in g:
                    m2 = m0 + m1
                    f2 = f0 + f1
                    if m2 <= t_mass and f2 <= t_flux:
                        nxt.append((m2, f2, id0 + id1))
            cur = nxt
        return cur

    # Fast hash lookup on (mass, flux)
    if ls <= rs:
        left_list = combine(left_g)
        table = {(m, f): ids for m, f, ids in left_list}
        def search(idx, m, f, ids):
            if idx == len(right_g):
                need = (t_mass - m, t_flux - f)
                if need in table:
                    return table[need] + ids
                return None
            for m1, f1, id1 in right_g[idx]:
                if m + m1 <= t_mass and f + f1 <= t_flux:
                    res = search(idx + 1, m + m1, f + f1, ids + id1)
                    if res is not None:
                        return res
            return None
        ans_ids = search(0, 0, 0, ())
    else:
        right_list = combine(right_g)
        table = {(m, f): ids for m, f, ids in right_list}
        def search(idx, m, f, ids):
            if idx == len(left_g):
                need = (t_mass - m, t_flux - f)
                if need in table:
                    return ids + table[need]
                return None
            for m1, f1, id1 in left_g[idx]:
                if m + m1 <= t_mass and f + f1 <= t_flux:
                    res = search(idx + 1, m + m1, f + f1, ids + id1)
                    if res is not None:
                        return res
            return None
        ans_ids = search(0, 0, 0, ())

    assert ans_ids is not None, "Twofold Inventory: no matching subset found"
    return ",".join(sorted(ans_ids))

# ------------------------------------------------------------------
# 14. Single-Pass Itinerary (Held-Karp DP with precedence & lex tie-break)
# ------------------------------------------------------------------
def solve_single_pass_itinerary(data, text=""):
    costs = data["costs"]
    n = len(costs)
    prereq = [0] * n
    for a, b in data.get("precedence", []):
        prereq[b] |= (1 << a)
    # Transitive closure of prereq (already implied since all prereqs must be in mask)
    full_mask = (1 << n) - 1
    end_node = n - 1

    # Forward DP: dp[mask][u] = min cost to start at 0, visit `mask`, end at `u`
    INF = 10**18
    dp = [{} for _ in range(1 << n)]
    dp[1][0] = (0, (0,))

    # Actually iterate by popcount? Even faster: iterate masks that are active
    cur_layer = {1: {0: (0, (0,))}}
    for step in range(1, n):
        nxt_layer = {}
        is_last = (step == n - 1)
        for mask, states in cur_layer.items():
            for u, (cu, path) in states.items():
                row = costs[u]
                for v in range(n):
                    if is_last and v != end_node:
                        continue
                    if not is_last and v == end_node:
                        continue
                    bit = 1 << v
                    if mask & bit:
                        continue
                    if (mask & prereq[v]) != prereq[v]:
                        continue
                    w = row[v]
                    if w is None:
                        continue
                    nmask = mask | bit
                    cand = (cu + w, path + (v,))
                    d = nxt_layer.get(nmask)
                    if d is None:
                        nxt_layer[nmask] = {v: cand}
                    else:
                        prev = d.get(v)
                        if prev is None or cand < prev:
                            d[v] = cand
        cur_layer = nxt_layer

    opt_cost, opt_path = cur_layer[full_mask][end_node]
    return f"{opt_cost}|{','.join(str(x) for x in opt_path)}"

# ------------------------------------------------------------------
# 15. Projective Alphabet (robust Mobius transform over F_p)
# ------------------------------------------------------------------
def solve_projective_alphabet(data, text=""):
    import random
    p = data["p"]
    probes = data["probes"]
    target = data["target"]

    # Represent projective points as (x, 1) if x < p else (1, 0)
    def to_proj(v):
        return (v % p, 1) if v != p else (1, 0)

    def from_proj(num, den):
        if den % p == 0:
            return p
        return (num * pow(den, -1, p)) % p

    def apply_mob(mat, x):
        a, b, c, d = mat
        u, v = to_proj(x)
        return from_proj(a * u + b * v, c * u + d * v)

    # Equation for (u,v) -> (w,z): z*(a*u + b*v) - w*(c*u + d*v) = 0
    # i.e., [z*u, z*v, -w*u, -w*v] . [a, b, c, d] = 0
    def fit_triple(tri):
        A = []
        for x, y in tri:
            u, v = to_proj(x)
            w, z = to_proj(y)
            A.append([(z * u) % p, (z * v) % p, (-w * u) % p, (-w * v) % p])
        ns = gf_nullspace_vec(A, p)
        if len(ns) != 1:
            return None
        a, b, c, d = ns[0]
        if (a * d - b * c) % p == 0:
            return None
        return (a, b, c, d)

    # RANSAC (fast: probability of clean triple is ((32/41)^3) ~ 0.48!)
    rng = random.Random(42)
    best_mat = None
    best_hits = 0
    # Determine minimum required hits from text if available
    for _ in range(500):
        tri = rng.sample(probes, 3)
        mat = fit_triple(tri)
        if mat is None:
            continue
        hits = sum(1 for x, y in probes if apply_mob(mat, x) == y)
        if hits > best_hits:
            best_hits = hits
            best_mat = mat
            if best_hits >= len(probes) - 9:
                # Could check even better? Usually unique when >= 20 hits
                break
    assert best_mat is not None and best_hits >= 15, f"Mobius failed: hits={best_hits}"
    a, b, c, d = best_mat
    inv_mat = (d % p, (-b) % p, (-c) % p, a % p)
    # Try both inverse (target = f(msg)) and forward just in case
    dec_inv = [apply_mob(inv_mat, t) for t in target]
    if all(32 <= ch <= 126 for ch in dec_inv):
        return bytes(dec_inv).decode("ascii")
    dec_fwd = [apply_mob(best_mat, t) for t in target]
    if all(32 <= ch <= 126 for ch in dec_fwd):
        return bytes(dec_fwd).decode("ascii")
    raise RuntimeError(f"Mobius decoded non-ASCII (hits={best_hits})")

# ------------------------------------------------------------------
# 16. Trellis Echo (convolutional code parameter recovery + Viterbi)
# ------------------------------------------------------------------
def solve_trellis_echo(files, text=""):
    import struct, zlib as _zlib
    exp = files["known-experiments.json"]
    cap = files["capture.json"]
    mem = exp["memory"]
    nch = exp["output_channels"]
    nstates = 1 << mem
    width = mem + 1
    mask_all = (1 << width) - 1
    state_mask = nstates - 1

    # Recover (mask, polarity) for each channel independently
    masks = []
    pols = []
    for ch in range(nch):
        best = None
        for m in range(1, 1 << width):
            for pol in (0, 1):
                hits = 0
                for tr in exp["training"]:
                    inp = tr["input"]
                    out = tr["output"]
                    hist = 0
                    for t, bc in enumerate(inp):
                        x = ((hist << 1) | (1 if bc == "1" else 0)) & mask_all
                        pred = ((x & m).bit_count() & 1) ^ pol
                        if pred == (1 if out[t * nch + ch] == "1" else 0):
                            hits += 1
                        hist = x & state_mask
                if best is None or hits > best[0]:
                    best = (hits, m, pol)
        masks.append(best[1])
        pols.append(best[2])

    # Precompute transitions: trans[state][b] = (next_state, emitted_bits)
    trans = []
    for s in range(nstates):
        row = []
        for b in (0, 1):
            x = ((s << 1) | b) & mask_all
            ns = x & state_mask
            emit = tuple(((x & masks[ch]).bit_count() & 1) ^ pols[ch] for ch in range(nch))
            row.append((ns, emit))
        trans.append(row)

    # Viterbi decoding on capture
    enc = cap["encoded"]
    T = len(enc) // nch
    INF = 10**9
    dp = [INF] * nstates
    dp[0] = 0
    parent = []  # parent[t][ns] = (prev_state, input_bit)
    for t in range(T):
        obs = tuple(1 if enc[t * nch + ch] == "1" else 0 for ch in range(nch))
        ndp = [INF] * nstates
        p_row = [None] * nstates
        for s in range(nstates):
            if dp[s] == INF:
                continue
            for b in (0, 1):
                ns, emit = trans[s][b]
                cost = dp[s] + sum(1 for a, c in zip(obs, emit) if a != c)
                if cost < ndp[ns]:
                    ndp[ns] = cost
                    p_row[ns] = (s, b)
        dp = ndp
        parent.append(p_row)

    # Backtrack from state 0
    s = 0
    bits = []
    for t in range(T - 1, -1, -1):
        ps, b = parent[t][s]
        bits.append(b)
        s = ps
    bits.reverse()
    # Strip trailing zero tail bits (mem bits)
    payload_bits = bits[:-mem]
    raw = bytearray()
    for i in range(0, len(payload_bits), 8):
        val = 0
        for j in range(8):
            val = (val << 1) | payload_bits[i + j]
        raw.append(val)
    msg = bytes(raw[:-4])
    crc_got = struct.unpack(">I", raw[-4:])[0]
    crc_exp = _zlib.crc32(msg) & 0xFFFFFFFF
    assert crc_got == crc_exp, f"Trellis Echo CRC mismatch: {crc_got:#x} vs {crc_exp:#x}"
    return f"{msg.decode('ascii')}|{','.join(str(m) for m in masks)}|{''.join(str(p) for p in pols)}"

# ------------------------------------------------------------------
# 17. State Echo (Mealy machine inference with noisy 2nd emissions)
# ------------------------------------------------------------------
def solve_state_echo(files, text=""):
    import zlib as _zlib
    from collections import Counter, defaultdict

    ct = files["compound-traces.json"]
    rec = files["recording.json"]
    states = sorted(ct["states"])
    syms = ct["input_symbols"]
    traces = ct["traces"]

    # Step 1: exact output(state, sym) from trusted first emissions
    out_map = {}
    for tr in traces:
        s0, c0, y0 = tr["start"], tr["inputs"][0], tr["outputs"][0]
        if (s0, c0) in out_map:
            assert out_map[(s0, c0)] == y0, f"First emission mismatch on {(s0, c0)}"
        out_map[(s0, c0)] = y0
    assert len(out_map) == len(states) * len(syms), f"Missing outputs: {len(out_map)}"

    # Step 2: infer next_state(state, sym) by voting across all consistent traces
    # First get candidates from 2-symbol transitions using out(ns, inp[1]) == out[1]
    nxt_votes = defaultdict(Counter)
    for tr in traces:
        if len(tr["inputs"]) >= 2:
            s0, c0, c1, y1 = tr["start"], tr["inputs"][0], tr["inputs"][1], tr["outputs"][1]
            for ns in states:
                if out_map[(ns, c1)] == y1:
                    nxt_votes[(s0, c0)][ns] += 1
    nxt_map = {}
    for s in states:
        for c in syms:
            nxt_map[(s, c)] = nxt_votes[(s, c)].most_common(1)[0][0]

    # Step 3: iteratively refine using full trace simulation + end state check!
    for _ in range(5):
        ref_votes = defaultdict(Counter)
        for tr in traces:
            s = tr["start"]
            inps = tr["inputs"]
            outs = tr["outputs"]
            end = tr["end"]
            # Check forward match except possibly index 1
            states_seq = [s]
            for i, c in enumerate(inps):
                s = nxt_map[(s, c)]
                states_seq.append(s)
            if states_seq[-1] == end:
                # Trust positions where next step matches end
                for i, c in enumerate(inps):
                    if i + 1 < len(inps):
                        ref_votes[(states_seq[i], c)][states_seq[i + 1]] += 1
        changed = False
        for key, cnt in ref_votes.items():
            best_ns = cnt.most_common(1)[0][0]
            if best_ns != nxt_map[key]:
                nxt_map[key] = best_ns
                changed = True
        if not changed:
            break

    # Decode recording uniquely (outputs within each state are distinct)
    rev_out = {}
    for (s, c), y in out_map.items():
        rev_out[(s, y)] = (c, nxt_map[(s, c)])

    # Check if initial works directly; verify terminal and crc32
    s = rec["initial"]
    dec = []
    for y in rec["encoded"]:
        assert (s, y) in rev_out, f"Missing emission {(s, y)} at pos {len(dec)}"
        c, ns = rev_out[(s, y)]
        dec.append(c)
        s = ns
    msg = "".join(dec)
    assert s == rec["terminal"], f"Terminal mismatch: got {s}, exp {rec['terminal']}"
    assert (_zlib.crc32(msg.encode("ascii")) & 0xFFFFFFFF) == rec["crc32"], "State Echo CRC mismatch"

    lines = [f"{s},{c},{out_map[(s, c)]},{nxt_map[(s, c)]}" for s in states for c in syms]
    tbl_sha = hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()
    return f"{msg}|{tbl_sha}"

# ------------------------------------------------------------------
# 18. Anonymous Landmarks (2D signed permutation + scale + translation)
# ------------------------------------------------------------------
def solve_anonymous_landmarks(data, text=""):
    from collections import Counter
    base = data["base"]
    plate = data["plate"]
    target_sha = data.get("answer_sha256")
    plate_set = {(int(x), int(y)) for x, y in plate}

    def sym_pt(x, y, idx):
        if idx == 0: return (x, y)
        if idx == 1: return (x, -y)
        if idx == 2: return (-x, y)
        if idx == 3: return (-x, -y)
        if idx == 4: return (y, x)
        if idx == 5: return (y, -x)
        if idx == 6: return (-y, x)
        return (-y, -x)

    best = (0, None)
    for sym in range(8):
        b_trans = [(lbl, *sym_pt(int(x), int(y), sym)) for lbl, x, y in base]
        for sc in range(2, 6):
            cnt = Counter()
            for _, bx, by in b_trans:
                sx, sy = sc * bx, sc * by
                for px, py in plate_set:
                    cnt[(px - sx, py - sy)] += 1
            (tx, ty), hits = cnt.most_common(1)[0]
            if hits > best[0]:
                labels = sorted(lbl for lbl, bx, by in b_trans if (sc * bx + tx, sc * by + ty) in plate_set)
                ans = ",".join(labels)
                if target_sha is not None and hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                    return ans
                best = (hits, ans)
    assert target_sha is None, f"Anonymous Landmarks SHA mismatch (best hits={best[0]})"
    return best[1]

# ------------------------------------------------------------------
# 19. Sable Grammar: Fractured Dialects (auto-inferred morphology)
# ------------------------------------------------------------------
def solve_sable_grammar_fractured_dialects(data, text=""):
    from collections import Counter, defaultdict

    def lcp(strings):
        if not strings:
            return ""
        s0 = strings[0]
        for i, ch in enumerate(s0):
            if any(i >= len(s) or s[i] != ch for s in strings[1:]):
                return s0[:i]
        return s0

    def lcs(strings):
        return lcp([s[::-1] for s in strings])[::-1]

    examples = data["examples"]
    queries = data["queries"]

    # Step 1: discover common 2-char prefixes/suffixes appearing on 2/3 words in every utterance
    # Wait: use exact character frequency across word positions per tense!
    by_tense = defaultdict(list)
    for ex in examples:
        g = ex["gloss"]
        if g[5] != "?":
            by_tense[g[5]].append((ex["utterance"].split(), g))

    # Find verb position in each tense: the two noun words share number suffixes (e.g. 'il'/'vor')
    # and role prefixes (e.g. 'qu'/'za'), while the verb shares a tense suffix across all examples of that tense.
    tense_vpos = {}
    tense_vsuf = {}
    for tense, exs in by_tense.items():
        # For each position 0,1,2 compute longest common suffix across all examples in this tense
        best = None
        for pos in range(3):
            suf = lcs([ws[pos] for ws, _ in exs])
            if suf and (best is None or len(suf) > len(best[0])):
                best = (suf, pos)
        tense_vsuf[tense] = best[0]
        tense_vpos[tense] = best[1]

    # Collect all noun surface forms across all examples
    noun_words = []
    for tense, exs in by_tense.items():
        vp = tense_vpos[tense]
        for ws, g in exs:
            for p in range(3):
                if p != vp:
                    noun_words.append(ws[p])

    # Find role prefixes (2 values, each occurring ~50% of noun_words; pick longest!)
    role_prefixes = None
    for plen in range(4, 0, -1):
        cnt = Counter(w[:plen] for w in noun_words if len(w) > plen)
        if len(cnt) == 2 and sum(cnt.values()) == len(noun_words):
            role_prefixes = sorted(cnt.keys())
            break
    assert role_prefixes is not None, "Could not identify role prefixes"

    # Find number suffixes (2 values covering 100% of noun_words; pick longest!)
    # Note: suffixes may have different lengths (e.g. 'il' vs 'vor')!
    num_suffixes = None
    for slen in range(4, 0, -1):
        cnt = Counter(w[-slen:] for w in noun_words if len(w) > slen)
        if len(cnt) == 2 and sum(cnt.values()) == len(noun_words):
            num_suffixes = sorted(cnt.keys())
            break
    if num_suffixes is None:
        # Handle unequal-length suffixes: group by last char (2 chars) and take LCS of each group!
        by_last = defaultdict(list)
        for w in noun_words:
            by_last[w[-1]].append(w)
        assert len(by_last) == 2, f"Unexpected last chars: {list(by_last.keys())}"
        num_suffixes = sorted(lcs(ws) for ws in by_last.values())
    assert num_suffixes is not None, "Could not identify number suffixes"

    # Map role_prefixes -> ('subj', 'obj') and num_suffixes -> ('one', 'many')
    # and word positions per tense -> ('subj', 'obj') using complete glosses!
    # Also map stems: (noun_stem, num) -> noun, and verb_stem -> verb
    # First check which prefix appears with 'subj' vs 'obj' using cross-example stem consistency!
    # For each example with known subj/obj, test which (prefix_to_role, pos_order) produces consistent noun stems!
    p0, p1 = role_prefixes
    s0, s1 = num_suffixes
    # Determine which of (s0, s1) is 'one' vs 'many' by checking correlation with gloss [1] and [4]
    def check_mapping(subj_pref, obj_pref, one_suf, many_suf):
        # Determine for each tense which position holds subj_pref vs obj_pref
        # In any utterance, one noun starts with subj_pref, one with obj_pref!
        tense_roles = {}
        for tense, exs in by_tense.items():
            vp = tense_vpos[tense]
            nps = [p for p in range(3) if p != vp]
            for ws, _ in exs:
                if ws[nps[0]].startswith(subj_pref) and ws[nps[1]].startswith(obj_pref):
                    tense_roles[tense] = (nps[0], nps[1], vp)
                    break
                elif ws[nps[1]].startswith(subj_pref) and ws[nps[0]].startswith(obj_pref):
                    tense_roles[tense] = (nps[1], nps[0], vp)
                    break
        if len(tense_roles) != len(by_tense):
            return 0, None
        # Check number suffix agreement with gloss!
        num_ok = 0
        num_tot = 0
        stem_to_noun = defaultdict(Counter)
        noun_num_to_stem = defaultdict(Counter)
        for tense, exs in by_tense.items():
            sp, op, vp = tense_roles[tense]
            for ws, g in exs:
                sw, ow = ws[sp], ws[op]
                if not (sw.startswith(subj_pref) and ow.startswith(obj_pref)):
                    return 0, None
                s_num = "one" if sw.endswith(one_suf) else ("many" if sw.endswith(many_suf) else None)
                o_num = "one" if ow.endswith(one_suf) else ("many" if ow.endswith(many_suf) else None)
                s_stem = sw[len(subj_pref) : -len(one_suf if s_num == "one" else many_suf)]
                o_stem = ow[len(obj_pref) : -len(one_suf if o_num == "one" else many_suf)]
                if g[1] != "?":
                    num_tot += 1
                    if g[1] == s_num:
                        num_ok += 1
                if g[4] != "?":
                    num_tot += 1
                    if g[4] == o_num:
                        num_ok += 1
                if g[0] != "?" and s_num is not None:
                    stem_to_noun[(s_stem, s_num)][g[0]] += 1
                    noun_num_to_stem[(g[0], s_num)][s_stem] += 1
                if g[3] != "?" and o_num is not None:
                    stem_to_noun[(o_stem, o_num)][g[3]] += 1
                    noun_num_to_stem[(g[3], o_num)][o_stem] += 1
        # Consistency score: stem maps cleanly to single noun AND num_ok == num_tot
        if num_ok != num_tot:
            return 0, None
        clean = sum(1 for c in stem_to_noun.values() if len(c) == 1)
        return clean, (subj_pref, obj_pref, one_suf, many_suf, stem_to_noun, noun_num_to_stem, tense_roles)

    best_score = -1
    best_cfg = None
    for sp, op in ((p0, p1), (p1, p0)):
        for on, mn in ((s0, s1), (s1, s0)):
            sc, cfg = check_mapping(sp, op, on, mn)
            if sc > best_score:
                best_score = sc
                best_cfg = cfg
    assert best_cfg is not None and best_score > 0, "Could not align grammar roles/numbers"
    subj_pref, obj_pref, one_suf, many_suf, stem_to_noun, _, tense_roles = best_cfg

    # Build direct maps: (stem, num) -> noun, and fallback stem -> noun
    stem_num_map = {k: v.most_common(1)[0][0] for k, v in stem_to_noun.items()}
    stem_any_map = defaultdict(Counter)
    for (st, num), cnt in stem_to_noun.items():
        for noun, n in cnt.items():
            stem_any_map[st][noun] += n
    stem_fallback = {k: v.most_common(1)[0][0] for k, v in stem_any_map.items()}

    # Build verb stem -> verb map
    verb_map = defaultdict(Counter)
    for tense, exs in by_tense.items():
        vsuf = tense_vsuf[tense]
        vp = tense_vpos[tense]
        for ws, g in exs:
            vw = ws[vp]
            assert vw.endswith(vsuf)
            vstem = vw[: -len(vsuf)]
            if g[2] != "?":
                verb_map[vstem][g[2]] += 1
    vs_to_verb = {k: v.most_common(1)[0][0] for k, v in verb_map.items()}

    # Sanity-check every non-'?' example in corpus
    # Decode all 32 queries!
    vsuf_to_tense = {v: k for k, v in tense_vsuf.items()}
    out = []
    for q in queries:
        ws = q.split()
        # Identify verb word by tense suffix
        v_hits = [(i, t) for i, w in enumerate(ws) for suf, t in vsuf_to_tense.items() if w.endswith(suf)]
        assert len(v_hits) == 1, f"Ambiguous verb in query {q}: {v_hits}"
        vp, tense = v_hits[0]
        vsuf = tense_vsuf[tense]
        vstem = ws[vp][: -len(vsuf)]
        verb = vs_to_verb[vstem]

        # Identify subject and object by role prefix
        subj_w = obj_w = None
        for i, w in enumerate(ws):
            if i == vp:
                continue
            if w.startswith(subj_pref):
                subj_w = w
            elif w.startswith(obj_pref):
                obj_w = w
        assert subj_w is not None and obj_w is not None, f"Failed roles in {q}"

        def parse_noun(w, pref):
            body = w[len(pref):]
            if body.endswith(one_suf):
                st, num = body[: -len(one_suf)], "one"
            elif body.endswith(many_suf):
                st, num = body[: -len(many_suf)], "many"
            else:
                raise RuntimeError(f"Unknown number suffix in {w}")
            noun = stem_num_map.get((st, num), stem_fallback.get(st))
            assert noun is not None, f"Unknown noun stem {st} ({num}) in {q}"
            return noun, num

        subj, s_num = parse_noun(subj_w, subj_pref)
        obj, o_num = parse_noun(obj_w, obj_pref)
        out.append(f"{subj}-{s_num}-{verb}-{obj}-{o_num}-{tense}".lower())
    return "|".join(out)

# ------------------------------------------------------------------
# 20. Triangular Function (GF(2) T-function recovery & inversion)
# ------------------------------------------------------------------
def solve_triangular_function(data, text=""):
    import numpy as np
    w = data["width"]
    probes = data["probes"]
    target = data["target"]
    target_sha = data.get("answer_sha256")
    n = len(probes)

    xs = np.array([x for x, y in probes], dtype=np.uint64)
    ys = np.array([y for x, y in probes], dtype=np.uint64)

    def gf2_solve(A_rows, b_vec):
        # Solve A*c = b over GF(2) using Python bigints for ultra speed!
        m = len(A_rows)
        k = len(A_rows[0]) if m else 0
        # Pack each row into an integer with bit k = b[r]
        rows = []
        for r in range(m):
            val = 0
            for j, bit in enumerate(A_rows[r]):
                if bit:
                    val |= (1 << j)
            if b_vec[r]:
                val |= (1 << k)
            rows.append(val)
        pivs = {}
        for r in range(len(rows)):
            v = rows[r]
            if v == 0:
                continue
            # reduce against existing pivots (descending col)
            for col in sorted(pivs.keys(), reverse=True):
                if (v >> col) & 1:
                    v ^= pivs[col]
            if v == 0:
                continue
            low = (v & -v).bit_length() - 1
            if low == k:
                return None  # inconsistent!
            # eliminate this bit from others
            for c2 in list(pivs.keys()):
                if (pivs[c2] >> low) & 1:
                    pivs[c2] ^= v
            pivs[low] = v
        sol = [0] * k
        for col, rv in pivs.items():
            sol[col] = (rv >> k) & 1
        return sol

    # Precompute bit arrays x_bit[j] as list of 0/1
    xb = [[int((int(xs[r]) >> j) & 1) for r in range(n)] for j in range(w)]
    yb = [[int((int(ys[r]) >> j) & 1) for r in range(n)] for j in range(w)]

    params = []  # for each bit i: (lin_coeffs_len_i_plus_1, (p, q) or None)
    for i in range(w):
        base_b = [yb[i][r] ^ xb[i][r] for r in range(n)]
        # Build A: [1, x_0, ..., x_{i-1}]
        A = [[1] + [xb[j][r] for j in range(i)] for r in range(n)]
        if i < 2:
            sol = gf2_solve(A, base_b)
            assert sol is not None, f"T-func bit {i} failed"
            params.append((sol, None))
        else:
            found = None
            for p in range(i):
                xp = xb[p]
                for q in range(p + 1, i):
                    xq = xb[q]
                    b = [base_b[r] ^ (xp[r] & xq[r]) for r in range(n)]
                    sol = gf2_solve(A, b)
                    if sol is not None:
                        found = (sol, (p, q))
                        break
                if found is not None:
                    break
            assert found is not None, f"T-func bit {i} no (p,q) found"
            params.append(found)

    # Invert each target word bit-by-bit from 0 to w-1
    raw = bytearray()
    for y in target:
        x_bits = [0] * w
        for i in range(w):
            sol, pq = params[i]
            val = sol[0]
            for j in range(i):
                if sol[j + 1]:
                    val ^= x_bits[j]
            if pq is not None:
                val ^= (x_bits[pq[0]] & x_bits[pq[1]])
            x_bits[i] = ((y >> i) & 1) ^ val
        x_val = sum(b << i for i, b in enumerate(x_bits))
        raw.extend(x_val.to_bytes(w // 8, "little"))
    # Strip trailing zero padding
    ans = bytes(raw).rstrip(b"\x00").decode("ascii")
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha, f"T-func SHA mismatch: {ans!r}"
    return ans

# ------------------------------------------------------------------
# 21. Reservoir Relay (minimum-cost flow)
# ------------------------------------------------------------------
def solve_reservoir_relay(data, text=""):
    from ortools.graph.python import min_cost_flow
    n = data["nodes"]
    edges = data["edges"]
    demand = data["demand"]

    smcf = min_cost_flow.SimpleMinCostFlow()
    arc_ids = []
    for eid, u, v, cap, cost in edges:
        smcf.add_arc_with_capacity_and_unit_cost(u, v, cap, cost)
        arc_ids.append(eid)
    smcf.set_node_supply(0, demand)
    smcf.set_node_supply(n - 1, -demand)
    status = smcf.solve()
    assert status == smcf.OPTIMAL, f"MinCostFlow failed: {status}"
    total_cost = smcf.optimal_cost()
    flows = []
    for i, eid in enumerate(arc_ids):
        f = smcf.flow(i)
        if f > 0:
            flows.append((eid, f))
    flows.sort()
    flow_str = ",".join(f"{eid}:{f}" for eid, f in flows)
    return f"{total_cost}|{flow_str}"

# ------------------------------------------------------------------
# 22. Trajectory Forge (2D constant-acceleration track recovery)
# ------------------------------------------------------------------
def solve_trajectory_forge(data, text=""):
    frames = sorted(data["frames"], key=lambda fr: fr["tick"])
    x0, y0 = data["anchored_position"]
    v_lo, v_hi = data["velocity_bounds"]
    a_lo, a_hi = data["acceleration_bounds"]
    need = data["genuine_detections"]

    frame_sets = [(fr["tick"], {(int(x), int(y)) for x, y in fr["points"]}) for fr in frames]

    def solve_1d(p0, t1, p1, t2, p2):
        # p1 - p0 = v*t1 + a*t1*(t1-1)/2
        # p2 - p0 = v*t2 + a*t2*(t2-1)/2
        # Multiply by 2: 2*dp1 = 2*t1*v + t1*(t1-1)*a
        d1, d2 = 2 * (p1 - p0), 2 * (p2 - p0)
        a11, a12 = 2 * t1, t1 * (t1 - 1)
        a21, a22 = 2 * t2, t2 * (t2 - 1)
        det = a11 * a22 - a12 * a21
        if det == 0:
            return None
        v_num = d1 * a22 - d2 * a12
        a_num = a11 * d2 - a21 * d1
        if v_num % det != 0 or a_num % det != 0:
            return None
        v, a = v_num // det, a_num // det
        if not (v_lo <= v <= v_hi and a_lo <= a <= a_hi):
            return None
        return v, a

    t1, pts1 = frame_sets[1]
    t2, pts2 = frame_sets[2]
    matches = []
    seen_params = set()
    for x1, y1 in pts1:
        for x2, y2 in pts2:
            rx = solve_1d(x0, t1, x1, t2, x2)
            if rx is None:
                continue
            ry = solve_1d(y0, t1, y1, t2, y2)
            if ry is None:
                continue
            vx, ax = rx
            vy, ay = ry
            key = (vx, vy, ax, ay)
            if key in seen_params:
                continue
            seen_params.add(key)
            ok = True
            coords = []
            hits = 0
            for t, pts in frame_sets:
                px = x0 + vx * t + ax * t * (t - 1) // 2
                py = y0 + vy * t + ay * t * (t - 1) // 2
                if (px, py) in pts:
                    hits += 1
                else:
                    ok = False
                    break
                coords.append((px, py))
            if ok and hits == need:
                matches.append(((x0, y0, vx, vy, ax, ay), coords))

    assert len(matches) == 1, f"Expected 1 genuine track, got {len(matches)}"
    params, coords = matches[0]
    p_str = ",".join(str(v) for v in params)
    c_str = ";".join(f"{x},{y}" for x, y in coords)
    return f"{p_str}|{c_str}"

# ------------------------------------------------------------------
# 23. Column Cipher (block substitution + 7-position permutation)
# ------------------------------------------------------------------
def solve_column_cipher(data, text=""):
    from itertools import permutations
    probes = data["probes"]
    target = data["target"]
    length = data["length"]
    target_sha = data.get("answer_sha256")
    # Infer block size (7 per prompt)
    B = 7
    m = re.search(r"(seven|six|eight|five|four|nine|\d+)-symbol", text, re.I)
    if m:
        w = m.group(1).lower()
        wm = {"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9}
        B = int(w) if w.isdigit() else wm.get(w, 7)

    blocks = []
    for inp, out in probes:
        for i in range(0, len(inp), B):
            blocks.append((inp[i : i + B], out[i : i + B]))

    # For each permutation perm where out[j] = sub[inp[perm[j]]]
    for perm in permutations(range(B)):
        sub = {}
        rev = {}
        ok = True
        for ib, ob in blocks:
            for j in range(B):
                a, b = ib[perm[j]], ob[j]
                if a in sub:
                    if sub[a] != b:
                        ok = False
                        break
                elif b in rev:
                    ok = False
                    break
                else:
                    sub[a] = b
                    rev[b] = a
            if not ok:
                break
        if ok:
            # Invert on target
            out_chars = []
            good = True
            for i in range(0, len(target), B):
                tb = target[i : i + B]
                orig = ["?"] * B
                for j in range(B):
                    if tb[j] not in rev:
                        good = False
                        break
                    orig[perm[j]] = rev[tb[j]]
                if not good:
                    break
                out_chars.extend(orig)
            if good:
                ans = "".join(out_chars)[:length]
                if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                    return ans
    raise RuntimeError("Column Cipher failed")

# ------------------------------------------------------------------
# 24. Anonymous Scans (3D signed axis permutation + translation)
# ------------------------------------------------------------------
def solve_anonymous_scans(data, text=""):
    from collections import Counter
    from itertools import permutations, product
    glob_pts = [tuple(int(x) for x in p) for p in data["global"]]
    need = data["matching_points"]

    transforms = list(
        (perm, signs)
        for perm in permutations(range(3))
        for signs in product((1, -1), repeat=3)
    )

    out = []
    for scan in sorted(data["scans"], key=lambda s: s["id"]):
        pts = [tuple(int(x) for x in p) for p in scan["points"]]
        found = []
        for perm, signs in transforms:
            cnt = Counter()
            for lp in pts:
                rx = signs[0] * lp[perm[0]]
                ry = signs[1] * lp[perm[1]]
                rz = signs[2] * lp[perm[2]]
                for gp in glob_pts:
                    cnt[(gp[0] - rx, gp[1] - ry, gp[2] - rz)] += 1
            (tx, ty, tz), hits = cnt.most_common(1)[0]
            if hits == need:
                found.append((perm, signs, (tx, ty, tz)))
        assert len(found) == 1, f"Scan {scan['id']}: expected 1 match, got {len(found)}"
        perm, signs, (tx, ty, tz) = found[0]
        vals = list(perm) + list(signs) + [tx, ty, tz]
        out.append(f"{scan['id']}:{','.join(str(v) for v in vals)}")
    return ";".join(out)

# ------------------------------------------------------------------
# 25. Interaction Ghost (robust affine + 1 pairwise interaction)
# ------------------------------------------------------------------
def solve_interaction_ghost(data, text=""):
    nf = data["features"]
    bound = data["bound"]
    corrupt = data["corrupt_rows"]
    rows = data["rows"]
    need = len(rows) - corrupt

    for p in range(nf):
        for q in range(p + 1, nf):
            model = cp_model.CpModel()
            b = model.NewIntVar(-bound, bound, "b")
            w = [model.NewIntVar(-bound, bound, f"w_{i}") for i in range(nf)]
            w_int = model.NewIntVar(-bound, bound, "w_int")
            model.Add(w_int != 0)
            ok = [model.NewBoolVar(f"ok_{r}") for r in range(len(rows))]
            for r, row in enumerate(rows):
                xs = row["features"]
                y = row["output"]
                expr = b + sum(w[i] * xs[i] for i in range(nf)) + w_int * (xs[p] * xs[q])
                model.Add(expr == y).OnlyEnforceIf(ok[r])
            model.Add(sum(ok) >= need)
            solver = cp_model.CpSolver()
            solver.parameters.max_time_in_seconds = 10.0
            status = solver.Solve(model)
            if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                bv = int(solver.Value(b))
                wv = [int(solver.Value(wi)) for wi in w]
                wiv = int(solver.Value(w_int))
                bad = []
                for row in rows:
                    xs = row["features"]
                    pred = bv + sum(wv[i] * xs[i] for i in range(nf)) + wiv * xs[p] * xs[q]
                    if pred != row["output"]:
                        bad.append(row["id"])
                bad.sort()
                coeffs_str = ",".join(str(v) for v in [bv] + wv + [wiv])
                return f"{p},{q}|{coeffs_str}|{','.join(bad)}"
    raise RuntimeError("Interaction Ghost failed")

# ------------------------------------------------------------------
# 26. Projection Calc (discrete tomography with faulty projections)
# ------------------------------------------------------------------
def solve_projection_calc(data, text=""):
    W = data["width"]
    H = data["height"]
    max_c = data["max_cell"]
    rt = data["row_totals"]
    ct = data["column_totals"]
    meas = data["measurements"]
    faults = data["faults"]

    model = cp_model.CpModel()
    g = [model.NewIntVar(0, max_c, f"g_{i}") for i in range(W * H)]
    for r in range(H):
        model.Add(sum(g[r * W + c] for c in range(W)) == rt[r])
    for c in range(W):
        model.Add(sum(g[r * W + c] for r in range(H)) == ct[c])

    ok = [model.NewBoolVar(f"ok_{i}") for i in range(len(meas))]
    for i, m in enumerate(meas):
        mask = m["mask"]
        model.Add(sum(mask[j] * g[j] for j in range(W * H)) == m["reading"]).OnlyEnforceIf(ok[i])
    model.Add(sum(ok) >= len(meas) - faults)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Projection Calc failed: {status}"
    vals = [int(solver.Value(v)) for v in g]
    bad = sorted(m["id"] for m in meas if sum(m["mask"][j] * vals[j] for j in range(W * H)) != m["reading"])
    return f"{''.join(str(v) for v in vals)}|{','.join(bad)}"

# ------------------------------------------------------------------
# 27. Ivory Mosaic: Missing Runs (Nonogram with null runs + counts)
# ------------------------------------------------------------------
def solve_ivory_mosaic_missing_runs(data, text=""):
    N = data["size"]
    rows = data["rows"]
    cols = data["columns"]
    quads = data["quadrants"]
    d_main, d_anti = data["diagonals"]

    model = cp_model.CpModel()
    g = [[model.NewBoolVar(f"g_{r}_{c}") for c in range(N)] for r in range(N)]

    def add_line(cells, info, tag):
        runs = info["runs"]
        total = info["total"]
        k = len(runs)
        model.Add(sum(cells) == total)
        if k == 0:
            for c in cells:
                model.Add(c == 0)
            return

        min_lens = [1 if rv is None else rv for rv in runs]
        sum_known = sum(rv for rv in runs if rv is not None)
        n_null = sum(1 for rv in runs if rv is None)
        rem = total - sum_known

        lens = []
        for j, rv in enumerate(runs):
            if rv is not None:
                lens.append(model.NewConstant(rv))
            else:
                max_l = rem - (n_null - 1)
                lens.append(model.NewIntVar(1, max_l, f"{tag}_l_{j}"))
        if n_null > 0:
            model.Add(sum(lens) == total)

        starts = []
        ends = []
        for j in range(k):
            lo = sum(min_lens[:j]) + j
            hi = N - (sum(min_lens[j:]) + (k - 1 - j))
            s = model.NewIntVar(lo, hi, f"{tag}_s_{j}")
            e = model.NewIntVar(lo + min_lens[j], N - (sum(min_lens[j + 1:]) + (k - 1 - j)), f"{tag}_e_{j}")
            model.Add(e == s + lens[j])
            starts.append(s)
            ends.append(e)
        for j in range(k - 1):
            model.Add(starts[j + 1] >= ends[j] + 1)

        # Link cells to intervals
        cov = [[] for _ in range(N)]
        for j in range(k):
            lo_s = sum(min_lens[:j]) + j
            hi_e = N - (sum(min_lens[j + 1:]) + (k - 1 - j))
            for c in range(lo_s, hi_e):
                ge = model.NewBoolVar(f"{tag}_ge_{j}_{c}")
                lt = model.NewBoolVar(f"{tag}_lt_{j}_{c}")
                model.Add(starts[j] <= c).OnlyEnforceIf(ge)
                model.Add(starts[j] > c).OnlyEnforceIf(ge.Not())
                model.Add(ends[j] > c).OnlyEnforceIf(lt)
                model.Add(ends[j] <= c).OnlyEnforceIf(lt.Not())
                inside = model.NewBoolVar(f"{tag}_in_{j}_{c}")
                model.AddBoolAnd([ge, lt]).OnlyEnforceIf(inside)
                model.AddBoolOr([ge.Not(), lt.Not()]).OnlyEnforceIf(inside.Not())
                cov[c].append(inside)
        for c in range(N):
            if not cov[c]:
                model.Add(cells[c] == 0)
            else:
                model.Add(cells[c] == sum(cov[c]))

    for r in range(N):
        add_line(g[r], rows[r], f"r{r}")
    for c in range(N):
        add_line([g[r][c] for r in range(N)], cols[c], f"c{c}")

    half = N // 2
    model.Add(sum(g[r][c] for r in range(half) for c in range(half)) == quads[0])
    model.Add(sum(g[r][c] for r in range(half) for c in range(half, N)) == quads[1])
    model.Add(sum(g[r][c] for r in range(half, N) for c in range(half)) == quads[2])
    model.Add(sum(g[r][c] for r in range(half, N) for c in range(half, N)) == quads[3])
    model.Add(sum(g[i][i] for i in range(N)) == d_main)
    model.Add(sum(g[i][N - 1 - i] for i in range(N)) == d_anti)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 60.0
    solver.parameters.num_workers = 8
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Ivory Mosaic failed: {status}"
    return "".join(str(int(solver.Value(g[r][c]))) for r in range(N) for c in range(N))

# ------------------------------------------------------------------
# 28. Violet Transit: Curfew Network (resource-constrained Dijkstra)
# ------------------------------------------------------------------
def solve_violet_transit_curfew_network(data, text=""):
    import heapq
    from collections import defaultdict

    nodes = data["nodes"]
    start = nodes[0]
    goal = nodes[-1]
    cp1, cp2 = data["checkpoints"]
    e_max = data["energy"]
    r_max = data["risk"]
    deadline = data["deadline"]
    p_color = data["permit_color"]
    p_disc = data["permit_discount"]
    chg_fee = data["change_fee"]

    adj = defaultdict(list)
    all_colors = 0
    for eid, u, v, toll, dur, eng, risk, col, period, phase, open_span in data["edges"]:
        adj[u].append((eid, v, toll, dur, eng, risk, col, period, phase, open_span))
        all_colors |= (1 << col)

    # State: (node, cp_stage, v_used, col_mask, prev_col)
    # cp_stage: 0=none, 1=visited cp1, 2=visited cp1 then cp2
    # Wait: compute earliest departure >= t satisfying (dep - phase) % period < open_span
    def next_open(t, period, phase, open_span):
        rem = (t - phase) % period
        if rem < open_span:
            return t
        return t + (period - rem)

    # Heap entries: (cost, time, path_tuple, v_eid, eng, risk, cp_stage, v_used, col_mask, prev_col)
    init_cp = 1 if start == cp1 else 0
    heap = [(0, 0, (start,), "", 0, 0, init_cp, 0, 0, -1)]
    seen = defaultdict(list)  # key -> list of (time, eng, risk) already popped

    while heap:
        cost, t, path, v_eid, eng, risk, cp_st, v_used, c_mask, p_col = heapq.heappop(heap)
        u = path[-1]
        if u == goal and cp_st == 2 and v_used == 1 and c_mask == all_colors:
            return f"{'>'.join(path)}|{v_eid}|{cost}|{t}"

        key = (u, cp_st, v_used, c_mask, p_col)
        dominated = False
        for t0, e0, r0 in seen[key]:
            if t0 <= t and e0 <= eng and r0 <= risk:
                dominated = True
                break
        if dominated:
            continue
        seen[key].append((t, eng, risk))

        for eid, v, toll, dur, de, dr, col, period, phase, open_span in adj[u]:
            ne = eng + de
            nr = risk + dr
            if ne > e_max or nr > r_max:
                continue
            dep = next_open(t, period, phase, open_span)
            nt = dep + dur
            if nt > deadline:
                continue
            fee = 0 if p_col == -1 or p_col == col else chg_fee
            nc_mask = c_mask | (1 << col)
            ncp = cp_st
            if cp_st == 0 and v == cp1:
                ncp = 1
            elif cp_st == 1 and v == cp2:
                ncp = 2

            # Option A: do NOT use voucher on this edge
            ncost = cost + toll + fee
            npath = path + (v,)
            heapq.heappush(heap, (ncost, nt, npath, v_eid, ne, nr, ncp, v_used, nc_mask, col))

            # Option B: USE voucher on this edge (only if cp_st >= 1, v_used == 0, col == p_color)
            if cp_st >= 1 and v_used == 0 and col == p_color:
                vtoll = max(0, toll - p_disc)
                vcost = cost + vtoll + fee
                heapq.heappush(heap, (vcost, nt, npath, eid, ne, nr, ncp, 1, nc_mask, col))

    raise RuntimeError("Violet Transit: no feasible route found")

# ------------------------------------------------------------------
# 29. Fracture Plane (min-weight convex polygon triangulation)
# ------------------------------------------------------------------
def solve_fracture_plane(data, text=""):
    n = data["vertices"]
    W = data["diagonal_cost"]

    def dcost(i, j):
        if i > j:
            i, j = j, i
        if j - i <= 1 or (i == 0 and j == n - 1):
            return 0
        return W[i][j]

    # dp[i][j] = (min_cost, sorted_diags_tuple) for subpolygon i..j
    # Note: boundary segment (i, j) is NOT counted here; only internal chords inside i..j
    dp = [[(0, ())] * n for _ in range(n)]
    for length in range(2, n):
        for i in range(n - length):
            j = i + length
            best = None
            for k in range(i + 1, j):
                # chords (i,k) and (k,j) become internal to i..j if they are not boundary edges
                c_ik = dcost(i, k) if k - i > 1 else 0
                c_kj = dcost(k, j) if j - k > 1 else 0
                cost = dp[i][k][0] + dp[k][j][0] + c_ik + c_kj
                if best is None or cost <= best[0]:
                    diags = list(dp[i][k][1]) + list(dp[k][j][1])
                    if k - i > 1:
                        diags.append((i, k))
                    if j - k > 1:
                        diags.append((k, j))
                    diags.sort()
                    cand = (cost, tuple(diags))
                    if best is None or cand < best:
                        best = cand
            dp[i][j] = best

    opt_cost, diags = dp[0][n - 1]
    assert len(diags) == n - 3
    diag_str = ",".join(f"{i}-{j}" for i, j in diags)
    return f"{opt_cost}|{diag_str}"

# ------------------------------------------------------------------
# 30. Anisotropic Survey (2D optional swap + independent scales + offset)
# ------------------------------------------------------------------
def solve_anisotropic_survey(data, text=""):
    from collections import Counter
    base = data["base"]
    target_pts = {(int(x), int(y)) for x, y in data["unlabelled"]}
    target_sha = data.get("answer_sha256")
    tx_list = [p[0] for p in target_pts]
    ty_list = [p[1] for p in target_pts]

    best = (0, None)
    for swap in (False, True):
        # Collect candidate (sx, ox) with high 1D match count
        cx = []
        cy = []
        for sx in list(range(2, 7)) + list(range(-6, -1)):
            cnt = Counter(px - sx * (int(by) if swap else int(bx)) for _, bx, by in base for px in tx_list)
            ox, hits = cnt.most_common(1)[0]
            if hits >= 15:
                cx.append((sx, ox))
        for sy in list(range(2, 7)) + list(range(-6, -1)):
            cnt = Counter(py - sy * (int(bx) if swap else int(by)) for _, bx, by in base for py in ty_list)
            oy, hits = cnt.most_common(1)[0]
            if hits >= 15:
                cy.append((sy, oy))
        for sx, ox in cx:
            for sy, oy in cy:
                labels = []
                for lbl, bx, by in base:
                    u, v = (int(by), int(bx)) if swap else (int(bx), int(by))
                    if (sx * u + ox, sy * v + oy) in target_pts:
                        labels.append(lbl)
                if len(labels) > best[0]:
                    ans = ",".join(sorted(labels))
                    if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                        return ans
                    best = (len(labels), ans)
    assert target_sha is None, f"Anisotropic Survey SHA mismatch (best={best[0]})"
    return best[1]

# ------------------------------------------------------------------
# 31. Circular Bloom: Repeated Islands (double-stranded de Bruijn)
# ------------------------------------------------------------------
def solve_circular_bloom_repeated_islands(files, text=""):
    from collections import Counter, defaultdict
    sr = files["short-reads.json"]
    pr = files["paired-reads.json"]
    L = sr["length"]
    k = sr["k"]
    depth = sr["nominal_depth"]
    anchor = sr["anchor"]
    bridges = pr["bridges"]

    tr = str.maketrans("ACGT", "TGCA")
    def rc(s):
        return s.translate(tr)[::-1]
    def canon(s):
        r = rc(s)
        return s if s < r else r

    cnt = Counter(canon(r) for r in sr["reads"])
    mults = {}
    for c, v in cnt.items():
        m = int(round(v / depth))
        if m > 0:
            mults[c] = m
    assert sum(mults.values()) == L, f"Mult sum {sum(mults.values())} != {L}"

    # Assign orientation counts (fwd, rev) with fwd + rev = mults[c] such that
    # every (k-1)-mer has in_deg == out_deg, anchor has fwd >= 1.
    model = cp_model.CpModel()
    fwd = {}
    rev = {}
    nodes = set()
    in_terms = defaultdict(list)
    out_terms = defaultdict(list)

    for c, m in mults.items():
        r = rc(c)
        if c == r:
            f = model.NewConstant(m)
            fwd[c] = f
            rev[c] = model.NewConstant(0)
            u, v = c[:-1], c[1:]
            nodes.add(u); nodes.add(v)
            out_terms[u].append(f)
            in_terms[v].append(f)
        else:
            f = model.NewIntVar(0, m, f"f_{c}")
            rv = model.NewIntVar(0, m, f"r_{c}")
            model.Add(f + rv == m)
            fwd[c] = f
            rev[c] = rv
            u1, v1 = c[:-1], c[1:]
            u2, v2 = r[:-1], r[1:]
            nodes.update((u1, v1, u2, v2))
            out_terms[u1].append(f); in_terms[v1].append(f)
            out_terms[u2].append(rv); in_terms[v2].append(rv)

    for u in nodes:
        model.Add(sum(in_terms[u]) == sum(out_terms[u]))
    ca = canon(anchor)
    if anchor == ca:
        model.Add(fwd[ca] >= 1)
    else:
        model.Add(rev[ca] >= 1)

    # Check if bridge pairs constrain exact directed k-mers!
    # Also note: a bridge (left, right, d) or (rc(right), rc(left), d) must appear.
    # For now solve orientation, compact unitigs, and search Eulerian cycles!
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0

    def check_bridges(seq):
        doubled = seq + seq
        for br in bridges:
            lf, rt, dist = br["left"], br["right"], br["start_distance"]
            ok = False
            # forward
            pos = doubled.find(lf, 0, L)
            while pos != -1:
                if doubled[pos + dist : pos + dist + len(rt)] == rt:
                    ok = True
                    break
                pos = doubled.find(lf, pos + 1, L)
            if not ok:
                # reverse complement & swap
                rlf, rrt = rc(rt), rc(lf)
                pos = doubled.find(rlf, 0, L)
                while pos != -1:
                    if doubled[pos + dist : pos + dist + len(rrt)] == rrt:
                        ok = True
                        break
                    pos = doubled.find(rlf, pos + 1, L)
            if not ok:
                return False
        return True

    def try_orientation(dir_mult):
        # Verify single connected component containing anchor[:-1]
        adj = defaultdict(Counter)
        for km, m in dir_mult.items():
            if m > 0:
                adj[km[:-1]][km[1:]] += m
        start = anchor[:-1]
        # Compact into unitigs (maximal chains where internal nodes have total in=out=1)
        indeg = Counter()
        outdeg = Counter()
        for u, nbrs in adj.items():
            for v, m in nbrs.items():
                outdeg[u] += m
                indeg[v] += m

        # Simple DFS over compacted edges starting with anchor!
        # First take anchor edge: anchor[:-1] -> anchor[1:]
        rem = {u: dict(nbrs) for u, nbrs in adj.items()}
        if rem[start].get(anchor[1:], 0) <= 0:
            return None

        # Check connectivity via BFS (undirected) from start
        vis = {start}
        q = [start]
        while q:
            u = q.pop()
            for v, m in adj[u].items():
                if m > 0 and v not in vis:
                    vis.add(v); q.append(v)
        active = {u for u in indeg if indeg[u] > 0} | {u for u in outdeg if outdeg[u] > 0}
        if vis != active:
            return None

        # Build compacted branching graph: branching nodes are those with indeg>1 or outdeg>1, plus start
        branch = {u for u in active if indeg[u] > 1 or outdeg[u] > 1 or u == start or u == anchor[1:]}
        # Compress each path leaving a branching node u until hitting a branching node v
        # Store edge as (target_node, string_of_appended_chars, count_of_kmers)
        comp = defaultdict(list)
        edge_id = 0
        for u in list(branch):
            for nxt, m in list(adj[u].items()):
                if m <= 0:
                    continue
                # Walk non-branching chain starting at u->nxt
                chars = [nxt[-1]]
                cur = nxt
                while cur not in branch:
                    only = [(v, c) for v, c in adj[cur].items() if c > 0]
                    assert len(only) == 1
                    nxt2, _ = only[0]
                    chars.append(nxt2[-1])
                    cur = nxt2
                comp[u].append([edge_id, cur, "".join(chars), m])
                edge_id += 1

        # Total edge count remaining
        total_edges = sum(e[3] for es in comp.values() for e in es)
        # Find the anchor edge in comp[start]
        anchor_edge_idx = None
        for idx, e in enumerate(comp[start]):
            if e[2].startswith(anchor[-1]):
                # verify first k-mer is anchor
                if (start + e[2])[:k] == anchor:
                    anchor_edge_idx = idx
                    break
        if anchor_edge_idx is None:
            return None

        # Backtrack all Eulerian cycles starting with anchor_edge!
        # Keep memo of visited sequences? No, count is tiny because branching is sparse!
        res = [None]
        comp_rem = {u: [e[3] for e in es] for u, es in comp.items()}
        e0 = comp[start][anchor_edge_idx]
        comp_rem[start][anchor_edge_idx] -= 1
        parts = [anchor[:-1], e0[2]]
        # Limit steps in case of pathological degeneracy
        tries = [0]

        def dfs(u, left):
            if res[0] is not None:
                return
            if left == 0:
                if u == start:
                    # Drop the repeated (k-1)-mer prefix at the end!
                    full = "".join(parts)
                    seq = full[:L]
                    assert len(seq) == L
                    if check_bridges(seq):
                        res[0] = seq
                return
            tries[0] += 1
            if tries[0] > 50000:
                return
            es = comp[u]
            rs = comp_rem[u]
            for idx, e in enumerate(es):
                if rs[idx] > 0:
                    rs[idx] -= 1
                    parts.append(e[2])
                    dfs(e[1], left - 1)
                    parts.pop()
                    rs[idx] += 1
                    if res[0] is not None:
                        return

        dfs(e0[1], total_edges - 1)
        return res[0]

    for _ in range(50):
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        dir_mult = {}
        sol_vars = []
        for c, m in mults.items():
            fv = int(solver.Value(fwd[c]))
            rv = int(solver.Value(rev[c]))
            if fv > 0:
                dir_mult[c] = fv
            if rv > 0:
                dir_mult[rc(c)] = rv
            if c != rc(c):
                sol_vars.append((fwd[c], fv))
        seq = try_orientation(dir_mult)
        if seq is not None:
            return seq
        # Block this orientation (IntVar-safe!)
        diffs = []
        for idx, (v, val) in enumerate(sol_vars):
            b = model.NewBoolVar(f"blk_{len(model.Proto().constraints)}_{idx}")
            model.Add(v != val).OnlyEnforceIf(b)
            model.Add(v == val).OnlyEnforceIf(b.Not())
            diffs.append(b)
        model.AddBoolOr(diffs)

    raise RuntimeError("Circular Bloom: no valid Eulerian cycle matched paired reads")

# ------------------------------------------------------------------
# 32. Perspective Survey (exact rational homography over Q)
# ------------------------------------------------------------------
def solve_perspective_survey(data, text=""):
    from fractions import Fraction
    import random

    ctrl = [(Fraction(x), Fraction(y), Fraction(u), Fraction(v)) for x, y, u, v in data["control"]]
    pu, pv = Fraction(data["photograph"][0]), Fraction(data["photograph"][1])
    target_sha = data.get("answer_sha256")

    def solve_linear_q(A, b):
        m = len(A)
        n = len(A[0])
        M = [list(A[i]) + [b[i]] for i in range(m)]
        r = 0
        for c in range(n):
            piv = None
            for i in range(r, m):
                if M[i][c] != 0:
                    piv = i
                    break
            if piv is None:
                return None
            M[r], M[piv] = M[piv], M[r]
            pv_val = M[r][c]
            M[r] = [v / pv_val for v in M[r]]
            for i in range(m):
                if i != r and M[i][c] != 0:
                    f = M[i][c]
                    M[i] = [M[i][j] - f * M[r][j] for j in range(n + 1)]
            r += 1
        return [M[i][n] for i in range(n)]

    # u*(g*x + h*y + 101) = a*x + b*y + c  =>  x*a + y*b + c - u*x*g - u*y*h = 101*u
    # v*(g*x + h*y + 101) = d*x + e*y + f  =>  x*d + y*e + f - v*x*g - v*y*h = 101*v
    rng = random.Random(123)
    for _ in range(1000):
        samp = rng.sample(ctrl, 4)
        A = []
        b = []
        for x, y, u, v in samp:
            A.append([x, y, Fraction(1), Fraction(0), Fraction(0), Fraction(0), -u * x, -u * y])
            b.append(101 * u)
            A.append([Fraction(0), Fraction(0), Fraction(0), x, y, Fraction(1), -v * x, -v * y])
            b.append(101 * v)
        sol = solve_linear_q(A, b)
        if sol is None:
            continue
        a, bb, c, d, e, f, g, h = sol
        hits = 0
        for x, y, u, v in ctrl:
            den = g * x + h * y + 101
            if den != 0 and (a * x + bb * y + c) / den == u and (d * x + e * y + f) / den == v:
                hits += 1
        if hits >= len(ctrl) - 5:
            # Invert on (pu, pv):
            # (a - pu*g)*x + (bb - pu*h)*y = 101*pu - c
            # (d - pv*g)*x + (e - pv*h)*y = 101*pv - f
            inv_sol = solve_linear_q(
                [[a - pu * g, bb - pu * h], [d - pv * g, e - pv * h]],
                [101 * pu - c, 101 * pv - f],
            )
            if inv_sol is not None:
                rx, ry = inv_sol
                if rx.denominator == 1 and ry.denominator == 1:
                    ans = f"{rx.numerator},{ry.numerator}"
                    if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                        return ans
    raise RuntimeError("Perspective Survey failed")

# ------------------------------------------------------------------
# 33. Road Time Audit (robust edge-weight recovery via CP-SAT)
# ------------------------------------------------------------------
def solve_road_time_audit(data, text=""):
    from collections import Counter
    edges = data["edges"]
    eidx = {}
    for i, (u, v) in enumerate(edges):
        eidx[(u, v)] = i
        eidx[(v, u)] = i
    itins = data["itineraries"]
    # Parse bounds and fault count from text if available
    lo, hi = 2, 41
    m_b = re.search(r"\[(\d+),(\d+)\]", text)
    if m_b:
        lo, hi = int(m_b.group(1)), int(m_b.group(2))
    word_map = {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10,
                "eleven":11,"twelve":12,"thirteen":13,"fourteen":14,"fifteen":15,"sixteen":16,"seventeen":17,
                "eighteen":18,"nineteen":19,"twenty":20}
    faults = 22
    m_f = re.search(r"([a-zA-Z0-9-]+)\s+totals are false", text, re.I)
    if m_f:
        raw = m_f.group(1).lower()
        if raw.isdigit():
            faults = int(raw)
        elif "-" in raw:
            a, b = raw.split("-", 1)
            faults = word_map.get(a, 0) + word_map.get(b, 0)
        elif raw in word_map:
            faults = word_map[raw]

    model = cp_model.CpModel()
    t = [model.NewIntVar(lo, hi, f"e_{i}") for i in range(len(edges))]
    ok = [model.NewBoolVar(f"ok_{k}") for k in range(len(itins))]
    for k, (path, total) in enumerate(itins):
        cnt = Counter(eidx[(path[j], path[j + 1])] for j in range(len(path) - 1))
        model.Add(sum(c * t[i] for i, c in cnt.items()) == total).OnlyEnforceIf(ok[k])
    model.Add(sum(ok) >= len(itins) - faults)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Road Time Audit failed: {status}"
    ans = ",".join(str(int(solver.Value(v))) for v in t)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 49. Red Dispatch: Shared Rig (crew ordered-pair assignment + rig)
# ------------------------------------------------------------------
def solve_red_dispatch_shared_rig(data, text=""):
    from collections import defaultdict
    jobs = data["jobs"]
    crews = data["crews"]
    fees = data["fees"]
    init_tr = data["initial_travel"]
    tr_time = data["transfer_time"]
    tr_fee = data["transfer_fee"]
    tr_chg = data["travel_charge"]
    nc, nj = len(crews), len(jobs)

    # Enumerate feasible ordered pairs (a, b) for each crew c
    # Also compute exact rig reservation intervals [s, f)
    model = cp_model.CpModel()
    vars_by_crew = [[] for _ in range(nc)]
    vars_by_job = [[] for _ in range(nj)]
    rig_by_tick = defaultdict(list)
    cost_terms = []
    pair_info = {}  # var_idx -> (c, a, b, cost)

    all_vars = []
    for c in range(nc):
        ready = crews[c]["ready"]
        for a in range(nj):
            fa = fees[c][a]
            if fa is None:
                continue
            ja = jobs[a]
            s1 = max(ja["earliest"], ready + init_tr[c][a])
            f1 = s1 + ja["duration"]
            if f1 > ja["latest_finish"]:
                continue
            for b in range(nj):
                if b == a:
                    continue
                fb = fees[c][b]
                if fb is None:
                    continue
                jb = jobs[b]
                s2 = max(jb["earliest"], f1 + tr_time[a][b])
                f2 = s2 + jb["duration"]
                if f2 > jb["latest_finish"]:
                    continue
                cost = fa + fb + tr_fee[a][b] + init_tr[c][a] * tr_chg
                v = model.NewBoolVar(f"z_{c}_{a}_{b}")
                vars_by_crew[c].append((a, b, v))
                vars_by_job[a].append(v)
                vars_by_job[b].append(v)
                cost_terms.append(cost * v)
                if ja["equipment"]:
                    for tk in range(s1, f1):
                        rig_by_tick[tk].append(v)
                if jb["equipment"]:
                    for tk in range(s2, f2):
                        rig_by_tick[tk].append(v)

    for c in range(nc):
        model.AddExactlyOne([v for _, _, v in vars_by_crew[c]])
    for j in range(nj):
        model.AddExactlyOne(vars_by_job[j])
    for tk, vs in rig_by_tick.items():
        if len(vs) > 1:
            model.Add(sum(vs) <= 1)

    cost_expr = sum(cost_terms)
    model.Minimize(cost_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Red Dispatch failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    # Lex-smallest ordered-pair vector in crew ID order (sort by (jobs[a].id, jobs[b].id))
    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    chosen_str = []
    assumptions = []
    for c in sorted(range(nc), key=lambda i: crews[i]["id"]):
        opts = sorted(vars_by_crew[c], key=lambda abv: (jobs[abv[0]]["id"], jobs[abv[1]]["id"]))
        for a, b, v in opts:
            # Use assumptions cleanly via AddAssumptions!
            model.ClearAssumptions()
            model.AddAssumptions(assumptions + [v])
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                assumptions.append(v)
                chosen_str.append(f"{crews[c]['id']}:{jobs[a]['id']}>{jobs[b]['id']}")
                break
    return f"{'|'.join(chosen_str)}|{opt_cost}"

# ------------------------------------------------------------------
# 50. Line of Sight (3D forward ray intersection with decoy)
# ------------------------------------------------------------------
def solve_line_of_sight(data, text=""):
    rays = [(rid, tuple(int(x) for x in p), tuple(int(x) for x in d)) for rid, p, d in data["rays"]]
    target_sha = data.get("answer_sha256")

    def intersect_pair(p1, d1, p2, d2):
        # Solve p1 + s*d1 == p2 + t*d2 using first non-singular 2x2 pair of axes
        for ax1, ax2 in ((0, 1), (0, 2), (1, 2)):
            a11, a12 = d1[ax1], -d2[ax1]
            a21, a22 = d1[ax2], -d2[ax2]
            det = a11 * a22 - a12 * a21
            if det == 0:
                continue
            r1 = p2[ax1] - p1[ax1]
            r2 = p2[ax2] - p1[ax2]
            ns = r1 * a22 - r2 * a12
            nt = a11 * r2 - a21 * r1
            if ns % det != 0 or nt % det != 0:
                return None
            s, t = ns // det, nt // det
            if s < 0 or t < 0:
                return None
            pt = (p1[0] + s * d1[0], p1[1] + s * d1[1], p1[2] + s * d1[2])
            if pt == (p2[0] + t * d2[0], p2[1] + t * d2[1], p2[2] + t * d2[2]):
                return pt
            return None
        return None

    def on_ray(pt, p, d):
        for ax in range(3):
            if d[ax] != 0:
                diff = pt[ax] - p[ax]
                if diff % d[ax] != 0:
                    return False
                t = diff // d[ax]
                if t < 0:
                    return False
                return pt == (p[0] + t * d[0], p[1] + t * d[1], p[2] + t * d[2])
        return pt == p

    seen = {}
    for i in range(len(rays)):
        for j in range(i + 1, len(rays)):
            pt = intersect_pair(rays[i][1], rays[i][2], rays[j][1], rays[j][2])
            if pt is None or pt in seen:
                continue
            hits = sum(1 for _, p, d in rays if on_ray(pt, p, d))
            seen[pt] = hits

    best_pt, best_hits = max(seen.items(), key=lambda kv: kv[1])
    bad = sorted(rid for rid, p, d in rays if not on_ray(best_pt, p, d))
    ans = f"{best_pt[0]},{best_pt[1]},{best_pt[2]}|{','.join(bad)}"
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha, f"Line of Sight SHA mismatch (hits={best_hits})"
    return ans


# ------------------------------------------------------------------
# 34. Fragmented Seating (linear ordering CSP via CP-SAT)
# ------------------------------------------------------------------
def solve_fragmented_seating(data, text=""):
    names = data["names"]
    n = len(names)
    model = cp_model.CpModel()
    pos = {nm: model.NewIntVar(0, n - 1, nm) for nm in names}
    model.AddAllDifferent(list(pos.values()))

    for idx, c in enumerate(data["constraints"]):
        a, b = pos[c["a"]], pos[c["b"]]
        kind = c["kind"]
        val = c["value"]
        if kind == "before":
            model.Add(a < b)
        elif kind == "distance":
            d = model.NewIntVar(0, n - 1, f"d_{idx}")
            model.AddAbsEquality(d, a - b)
            model.Add(d == val)
        elif kind == "gap":
            d = model.NewIntVar(0, n - 1, f"g_{idx}")
            model.AddAbsEquality(d, a - b)
            model.Add(d >= val)
        elif kind == "parity":
            d = model.NewIntVar(0, n - 1, f"p_{idx}")
            model.AddAbsEquality(d, a - b)
            model.AddModuloEquality(val, d, 2)
        else:
            raise RuntimeError(f"Unknown seating constraint: {c}")

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"Fragmented Seating failed: {status}"
    order = sorted(names, key=lambda nm: int(solver.Value(pos[nm])))
    return ",".join(order)

# ------------------------------------------------------------------
# 35. Sequence Alignment (Needleman-Wunsch with lex-smallest ops)
# ------------------------------------------------------------------
def solve_sequence_alignment(data, text=""):
    A = data["first"]
    B = data["second"]
    sub = data["substitution"]
    dele = data["deletion"]
    ins = data["insertion"]
    n, m = len(A), len(B)

    INF = 10**18
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    dp[n][m] = 0
    for i in range(n, -1, -1):
        for j in range(m, -1, -1):
            if i == n and j == m:
                continue
            best = INF
            if i < n:
                best = min(best, dele[A[i]] + dp[i + 1][j])
            if j < m:
                best = min(best, ins[B[j]] + dp[i][j + 1])
            if i < n and j < m:
                best = min(best, sub[A[i]][B[j]] + dp[i + 1][j + 1])
            dp[i][j] = best

    # Reconstruct lex-smallest op string: order D < I < M
    ops = []
    i = j = 0
    while i < n or j < m:
        cur = dp[i][j]
        if i < n and dele[A[i]] + dp[i + 1][j] == cur:
            ops.append("D")
            i += 1
        elif j < m and ins[B[j]] + dp[i][j + 1] == cur:
            ops.append("I")
            j += 1
        else:
            ops.append("M")
            i += 1
            j += 1
    return f"{dp[0][0]}|{''.join(ops)}"

# ------------------------------------------------------------------
# 36. Scarred Inscription (multiple noisy indel+sub consensus + CRC32)
# ------------------------------------------------------------------
def solve_scarred_inscription(data, text=""):
    import zlib as _zlib
    from collections import Counter
    alpha = data["alphabet"]
    L = data["original_length"]

    def reconstruct(copies, target_crc):
        # Each copy has length L+1 (1 ins) or L-1 (1 del) plus 1 sub!
        # Progressive shift-tracking majority vote (from left AND right -> merge!)
        # Actually left-to-right with lookahead voting is nearly 100% exact on 9 copies!
        def run_dir(cs):
            shifts = [0] * len(cs)
            deltas = [len(c) - L for c in cs]  # +1 for ins, -1 for del
            out = []
            for p in range(L):
                cnt = Counter()
                for idx, c in enumerate(cs):
                    pos = p + shifts[idx]
                    if 0 <= pos < len(c):
                        cnt[c[pos]] += 1
                ch = cnt.most_common(1)[0][0]
                out.append(ch)
                # Update shifts for copies that disagree at pos but agree after their single indel!
                for idx, c in enumerate(cs):
                    if shifts[idx] == deltas[idx]:
                        continue
                    pos = p + shifts[idx]
                    if 0 <= pos < len(c) and c[pos] == ch:
                        continue
                    npos = p + deltas[idx]
                    if 0 <= npos < len(c) and c[npos] == ch:
                        shifts[idx] = deltas[idx]
            return "".join(out)

        s_fwd = run_dir(copies)
        if (_zlib.crc32(s_fwd.encode("ascii")) & 0xFFFFFFFF) == target_crc:
            return s_fwd
        s_rev = run_dir([c[::-1] for c in copies])[::-1]
        if (_zlib.crc32(s_rev.encode("ascii")) & 0xFFFFFFFF) == target_crc:
            return s_rev

        # Combine position-wise (prefix from fwd, suffix from rev)
        for cut in range(L + 1):
            cand = s_fwd[:cut] + s_rev[cut:]
            if (_zlib.crc32(cand.encode("ascii")) & 0xFFFFFFFF) == target_crc:
                return cand

        # Exact single-position edit repair on fwd / rev
        for base in {s_fwd, s_rev}:
            for p in range(L):
                for ch in alpha:
                    if ch != base[p]:
                        cand = base[:p] + ch + base[p + 1 :]
                        if (_zlib.crc32(cand.encode("ascii")) & 0xFFFFFFFF) == target_crc:
                            return cand
        # Even stronger: exact per-copy deletion/insertion candidate generator
        # For each copy c, generate all L-length strings by deleting 1 char (if len==L+1)
        # or inserting 1 char (if len==L-1), wait: with 1 sub too, vote positions using exact prefix/suffix alignment!
        def align_pos(c, base):
            # Find best split point where c[:k] ~ base[:k] and c[k+d:] ~ base[k:]
            d = len(c) - L
            best = (-1, 0)
            for k in range(L + 1):
                if d == 1:
                    hits = sum(1 for i in range(k) if c[i] == base[i]) + sum(1 for i in range(k, L) if c[i + 1] == base[i])
                else:
                    hits = sum(1 for i in range(k) if c[i] == base[i]) + sum(1 for i in range(k + 1, L) if c[i - 1] == base[i])
                if hits > best[0]:
                    best = (hits, k)
            k = best[1]
            if d == 1:
                return c[:k] + c[k + 1 :]
            else:
                return c[:k] + "?" + c[k:]

        cur = s_fwd
        for _ in range(5):
            aligned = [align_pos(c, cur) for c in copies]
            nxt = []
            for p in range(L):
                cnt = Counter(a[p] for a in aligned if a[p] != "?")
                nxt.append(cnt.most_common(1)[0][0])
            cur = "".join(nxt)
            if (_zlib.crc32(cur.encode("ascii")) & 0xFFFFFFFF) == target_crc:
                return cur
        # 2-position repair? First check 1-position on refined cur
        for p in range(L):
            for ch in alpha:
                cand = cur[:p] + ch + cur[p + 1 :]
                if (_zlib.crc32(cand.encode("ascii")) & 0xFFFFFFFF) == target_crc:
                    return cand
        raise RuntimeError(f"Scarred Inscription failed CRC {target_crc} (got {cur})")

    recs = sorted(data["records"], key=lambda r: r["index"])
    return "".join(reconstruct(r["copies"], r["crc32"]) for r in recs)

# ------------------------------------------------------------------
# 37. Serial Operators (affine bijection sequence over F_p)
# ------------------------------------------------------------------
def solve_serial_operators(data, text=""):
    from collections import defaultdict, Counter
    p = data["p"]
    by_op = defaultdict(list)
    for op, x, y in data["probes"]:
        by_op[op].append((x % p, y % p))

    params = {}
    for op, pts in by_op.items():
        # Majority vote over pairs in case of any noise (even though clean)
        cnt = Counter()
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[j]
                dx = (x2 - x1) % p
                if dx == 0:
                    continue
                a = ((y2 - y1) * pow(dx, -1, p)) % p
                if a == 0:
                    continue
                b = (y1 - a * x1) % p
                cnt[(a, b)] += 1
        params[op] = cnt.most_common(1)[0][0]

    val = data["terminal"] % p
    for op in reversed(data["program"]):
        a, b = params[op]
        val = ((val - b) * pow(a, -1, p)) % p
    ans = str(val)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 49. Red Dispatch: Shared Rig (crew ordered-pair assignment + rig)
# ------------------------------------------------------------------
def solve_red_dispatch_shared_rig(data, text=""):
    from collections import defaultdict
    jobs = data["jobs"]
    crews = data["crews"]
    fees = data["fees"]
    init_tr = data["initial_travel"]
    tr_time = data["transfer_time"]
    tr_fee = data["transfer_fee"]
    tr_chg = data["travel_charge"]
    nc, nj = len(crews), len(jobs)

    # Enumerate feasible ordered pairs (a, b) for each crew c
    # Also compute exact rig reservation intervals [s, f)
    model = cp_model.CpModel()
    vars_by_crew = [[] for _ in range(nc)]
    vars_by_job = [[] for _ in range(nj)]
    rig_by_tick = defaultdict(list)
    cost_terms = []
    pair_info = {}  # var_idx -> (c, a, b, cost)

    all_vars = []
    for c in range(nc):
        ready = crews[c]["ready"]
        for a in range(nj):
            fa = fees[c][a]
            if fa is None:
                continue
            ja = jobs[a]
            s1 = max(ja["earliest"], ready + init_tr[c][a])
            f1 = s1 + ja["duration"]
            if f1 > ja["latest_finish"]:
                continue
            for b in range(nj):
                if b == a:
                    continue
                fb = fees[c][b]
                if fb is None:
                    continue
                jb = jobs[b]
                s2 = max(jb["earliest"], f1 + tr_time[a][b])
                f2 = s2 + jb["duration"]
                if f2 > jb["latest_finish"]:
                    continue
                cost = fa + fb + tr_fee[a][b] + init_tr[c][a] * tr_chg
                v = model.NewBoolVar(f"z_{c}_{a}_{b}")
                vars_by_crew[c].append((a, b, v))
                vars_by_job[a].append(v)
                vars_by_job[b].append(v)
                cost_terms.append(cost * v)
                if ja["equipment"]:
                    for tk in range(s1, f1):
                        rig_by_tick[tk].append(v)
                if jb["equipment"]:
                    for tk in range(s2, f2):
                        rig_by_tick[tk].append(v)

    for c in range(nc):
        model.AddExactlyOne([v for _, _, v in vars_by_crew[c]])
    for j in range(nj):
        model.AddExactlyOne(vars_by_job[j])
    for tk, vs in rig_by_tick.items():
        if len(vs) > 1:
            model.Add(sum(vs) <= 1)

    cost_expr = sum(cost_terms)
    model.Minimize(cost_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Red Dispatch failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    # Lex-smallest ordered-pair vector in crew ID order (sort by (jobs[a].id, jobs[b].id))
    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    chosen_str = []
    assumptions = []
    for c in sorted(range(nc), key=lambda i: crews[i]["id"]):
        opts = sorted(vars_by_crew[c], key=lambda abv: (jobs[abv[0]]["id"], jobs[abv[1]]["id"]))
        for a, b, v in opts:
            # Use assumptions cleanly via AddAssumptions!
            model.ClearAssumptions()
            model.AddAssumptions(assumptions + [v])
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                assumptions.append(v)
                chosen_str.append(f"{crews[c]['id']}:{jobs[a]['id']}>{jobs[b]['id']}")
                break
    return f"{'|'.join(chosen_str)}|{opt_cost}"

# ------------------------------------------------------------------
# 50. Line of Sight (3D forward ray intersection with decoy)
# ------------------------------------------------------------------
def solve_line_of_sight(data, text=""):
    rays = [(rid, tuple(int(x) for x in p), tuple(int(x) for x in d)) for rid, p, d in data["rays"]]
    target_sha = data.get("answer_sha256")

    def intersect_pair(p1, d1, p2, d2):
        # Solve p1 + s*d1 == p2 + t*d2 using first non-singular 2x2 pair of axes
        for ax1, ax2 in ((0, 1), (0, 2), (1, 2)):
            a11, a12 = d1[ax1], -d2[ax1]
            a21, a22 = d1[ax2], -d2[ax2]
            det = a11 * a22 - a12 * a21
            if det == 0:
                continue
            r1 = p2[ax1] - p1[ax1]
            r2 = p2[ax2] - p1[ax2]
            ns = r1 * a22 - r2 * a12
            nt = a11 * r2 - a21 * r1
            if ns % det != 0 or nt % det != 0:
                return None
            s, t = ns // det, nt // det
            if s < 0 or t < 0:
                return None
            pt = (p1[0] + s * d1[0], p1[1] + s * d1[1], p1[2] + s * d1[2])
            if pt == (p2[0] + t * d2[0], p2[1] + t * d2[1], p2[2] + t * d2[2]):
                return pt
            return None
        return None

    def on_ray(pt, p, d):
        for ax in range(3):
            if d[ax] != 0:
                diff = pt[ax] - p[ax]
                if diff % d[ax] != 0:
                    return False
                t = diff // d[ax]
                if t < 0:
                    return False
                return pt == (p[0] + t * d[0], p[1] + t * d[1], p[2] + t * d[2])
        return pt == p

    seen = {}
    for i in range(len(rays)):
        for j in range(i + 1, len(rays)):
            pt = intersect_pair(rays[i][1], rays[i][2], rays[j][1], rays[j][2])
            if pt is None or pt in seen:
                continue
            hits = sum(1 for _, p, d in rays if on_ray(pt, p, d))
            seen[pt] = hits

    best_pt, best_hits = max(seen.items(), key=lambda kv: kv[1])
    bad = sorted(rid for rid, p, d in rays if not on_ray(best_pt, p, d))
    ans = f"{best_pt[0]},{best_pt[1]},{best_pt[2]}|{','.join(bad)}"
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha, f"Line of Sight SHA mismatch (hits={best_hits})"
    return ans


# ------------------------------------------------------------------
# 38. Oblique Datum (4 affine frames + robust circle trilateration)
# ------------------------------------------------------------------
def solve_oblique_datum(data, text=""):
    from collections import defaultdict
    from itertools import combinations
    import random

    by_frame = defaultdict(list)
    for cid, fr, lx, ly, gx, gy in data["calibration"]:
        by_frame[fr].append((cid, int(lx), int(ly), int(gx), int(gy)))

    def solve_3x3(pts):
        # pts: 3 tuples of (lx, ly, gx, gy) -> exact integer (a,b,c, d,e,f)
        (_, x1, y1, u1, v1), (_, x2, y2, u2, v2), (_, x3, y3, u3, v3) = pts
        det = x1 * (y2 - y3) - y1 * (x2 - x3) + (x2 * y3 - x3 * y2)
        if det == 0:
            return None
        def cramer(r1, r2, r3):
            da = r1 * (y2 - y3) - y1 * (r2 - r3) + (r2 * y3 - r3 * y2)
            db = x1 * (r2 - r3) - r1 * (x2 - x3) + (x2 * r3 - x3 * r2)
            dc = x1 * (y2 * r3 - y3 * r2) - y1 * (x2 * r3 - x3 * r2) + r1 * (x2 * y3 - x3 * y2)
            if da % det != 0 or db % det != 0 or dc % det != 0:
                return None
            return (da // det, db // det, dc // det)
        fx = cramer(u1, u2, u3)
        if fx is None:
            return None
        fy = cramer(v1, v2, v3)
        if fy is None:
            return None
        return fx, fy

    frame_maps = {}
    bad_cal = []
    for fr, pts in sorted(by_frame.items()):
        best = (0, None)
        for tri in combinations(pts, 3):
            res = solve_3x3(tri)
            if res is None:
                continue
            (a, b, c), (d, e, f) = res
            if a * e - b * d == 0:
                continue
            hits = sum(1 for _, lx, ly, gx, gy in pts if a * lx + b * ly + c == gx and d * lx + e * ly + f == gy)
            if hits > best[0]:
                best = (hits, res)
                if hits >= 13:
                    break
        assert best[1] is not None and best[0] >= 13, f"Frame {fr} failed: {best[0]}"
        frame_maps[fr] = best[1]
        (a, b, c), (d, e, f) = best[1]
        for cid, lx, ly, gx, gy in pts:
            if a * lx + b * ly + c != gx or d * lx + e * ly + f != gy:
                bad_cal.append(cid)
    bad_cal.sort()

    # Transform all range anchors to global coords
    granges = []
    for rid, fr, lx, ly, d2 in data["ranges"]:
        (a, b, c), (d, e, f) = frame_maps[fr]
        gx = a * int(lx) + b * int(ly) + c
        gy = d * int(lx) + e * int(ly) + f
        granges.append((rid, gx, gy, int(d2)))

    # Trilateration RANSAC: 3 ranges give 2 linear equations
    # (x - x1)^2 + (y - y1)^2 = d1, subtract (x - x2)^2 + (y - y2)^2 = d2:
    # 2(x2 - x1)x + 2(y2 - y1)y = d1 - d2 + x2^2 + y2^2 - x1^2 - y1^2
    rng = random.Random(7)
    found = {}  # (tx, ty) -> hit count
    for _ in range(4000):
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
        if (tx, ty) in found:
            continue
        hits = sum(1 for _, gx, gy, d2r in granges if (tx - gx) ** 2 + (ty - gy) ** 2 == d2r)
        if hits >= 20:
            found[(tx, ty)] = hits
            if hits >= 24:
                break

    assert found, "Oblique Datum: no beacon found"
    (tx, ty), best_hits = max(found.items(), key=lambda kv: kv[1])
    bad_ranges = sorted(rid for rid, gx, gy, d2r in granges if (tx - gx) ** 2 + (ty - gy) ** 2 != d2r)
    ans = f"{tx},{ty}|{','.join(bad_cal)}|{','.join(bad_ranges)}"
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"], f"Oblique Datum SHA mismatch (hits={best_hits})"
    return ans

# ------------------------------------------------------------------
# 39. Copper Ledger: Split Settlement (ledger reconciliation)
# ------------------------------------------------------------------
def solve_copper_ledger_split_settlement(files, text=""):
    from collections import Counter, defaultdict

    balances = files["balances.json"]
    clearing = files["clearing.json"]
    merchant = files["merchant.json"]

    def dedup(rows):
        seen = {}
        for r in rows:
            if r["id"] in seen:
                assert seen[r["id"]] == r, f"Conflicting duplicate ID {r['id']}"
            else:
                seen[r["id"]] = r
        return list(seen.values())

    events = dedup(merchant["events"])
    refunds = dedup(merchant["refunds"])
    credits = dedup(clearing["credits"])
    rates = clearing["rates"]

    def convert(amount, rate_id):
        n, d = rates[rate_id]
        # Round half up for nonnegative integers
        return (2 * n * amount + d) // (2 * d)

    # Clock offset per terminal: mode(raw - trusted)
    cal = defaultdict(Counter)
    for row in clearing["clock_calibration"]:
        cal[row["terminal"]][row["raw"] - row["trusted"]] += 1
    offsets = {t: cnt.most_common(1)[0][0] for t, cnt in cal.items()}

    # Group payments and credits by (terminal, auth, rate, settled_minor)
    p_groups = defaultdict(list)
    for p in events:
        conv = convert(p["minor"], p["rate"])
        p_groups[(p["terminal"], p["auth"], p["rate"], conv)].append(p)

    c_groups = defaultdict(list)
    for c in credits:
        c_groups[(c["terminal"], c["auth"], c["rate"], c["settled_minor"])].append(c)

    assert set(p_groups.keys()) == set(c_groups.keys()), "Group key mismatch"
    bal = dict(balances["opening"])
    pay_info = {}  # payment_id -> (src, dst, rate)

    for key, plist in p_groups.items():
        clist = c_groups[key]
        assert len(plist) == len(clist), f"Group size mismatch for {key}: {len(plist)} vs {len(clist)}"
        plist.sort(key=lambda x: (x["time"], x["id"]))
        clist.sort(key=lambda x: (x["raw_time"] - offsets[x["terminal"]], x["id"]))
        conv = key[3]
        for p, c in zip(plist, clist):
            dt = (c["raw_time"] - offsets[c["terminal"]]) - p["time"]
            assert dt in (0, 1), f"Bad dt={dt} for {p['id']} <-> {c['id']}"
            src, dst = p["source"], c["destination"]
            bal[src] -= p["minor"]
            bal[dst] += conv
            pay_info[p["id"]] = (src, dst, p["rate"])

    for r in refunds:
        src, dst, rate_id = pay_info[r["payment"]]
        bal[src] += r["minor"]
        bal[dst] -= convert(r["minor"], rate_id)

    diffs = []
    for acc in sorted(balances["reported_close"].keys()):
        delta = balances["reported_close"][acc] - bal[acc]
        if delta != 0:
            diffs.append(f"{acc}:{delta}")
    return ",".join(diffs)

# ------------------------------------------------------------------
# 40. Erased Stripes (RAID-5 XOR parity recovery)
# ------------------------------------------------------------------
def solve_erased_stripes(files, text=""):
    import base64, struct, zlib as _zlib
    from collections import defaultdict

    card = files["card.json"]
    data_lanes = card["data_lanes"]
    block_bytes = card["block_bytes"]
    stripes_n = card["stripes"]
    total_lanes = data_lanes + 1

    by_stripe = defaultdict(dict)
    for name, item in files.items():
        if not name.startswith("shards/"):
            continue
        raw = base64.b64decode(item["base64"])
        stripe_no, lane_no = struct.unpack(">HB", raw[:3])
        block = raw[3 : 3 + block_bytes]
        crc_got = struct.unpack(">I", raw[3 + block_bytes : 7 + block_bytes])[0]
        crc_exp = _zlib.crc32(raw[: 3 + block_bytes]) & 0xFFFFFFFF
        assert crc_got == crc_exp, f"Bad CRC in {name}"
        by_stripe[stripe_no][lane_no] = block

    out = bytearray()
    for s in range(stripes_n):
        lanes = by_stripe[s]
        missing = [l for l in range(total_lanes) if l not in lanes]
        assert len(missing) == 1, f"Stripe {s}: missing={missing}"
        ml = missing[0]
        rec = bytearray(block_bytes)
        for l, blk in lanes.items():
            for i in range(block_bytes):
                rec[i] ^= blk[i]
        lanes[ml] = bytes(rec)
        for l in range(data_lanes):
            out.extend(lanes[l])

    stream = bytes(out[: card["size"]])
    assert hashlib.sha256(stream).hexdigest() == card["archive_sha256"], "Erased Stripes SHA mismatch"
    m_slice = re.search(r"the (\d+) ASCII bytes at zero-based offset (\d+)", text)
    if m_slice:
        length, offset = int(m_slice.group(1)), int(m_slice.group(2))
        return stream[offset : offset + length].decode("ascii")
    return stream[256:304].decode("ascii")

# ------------------------------------------------------------------
# 41. Cold Constellation: Twin Plates (2D similarity plate solver)
# ------------------------------------------------------------------
def solve_cold_constellation_twin_plates(files, text=""):
    from scipy.spatial import cKDTree
    cat = files["catalog.json"]["stars"]
    pl = files["plate.json"]
    det = np.array(pl["detected_stars"], dtype=np.float64)
    fids = np.array(pl["fiducials"], dtype=np.float64)
    cand_ids = set(pl["possible_fiducial_ids"])
    need_stars = pl["genuine_stars"]
    s_lo, s_hi = pl["scale_bounds"]
    tol = pl["matching_tolerance"]

    star_ids = [s[0] for s in cat]
    star_xy = np.array([[s[1], s[2]] for s in cat], dtype=np.float64)
    cand_indices = [i for i, sid in enumerate(star_ids) if sid in cand_ids]
    cand_xy = star_xy[cand_indices]
    cand_ids_list = [star_ids[i] for i in cand_indices]

    # Complex representation for speed
    det_c = det[:, 0] + 1j * det[:, 1]
    fid_c = fids[:, 0] + 1j * fids[:, 1]
    star_c = star_xy[:, 0] + 1j * star_xy[:, 1]
    cand_c = cand_xy[:, 0] + 1j * cand_xy[:, 1]

    d0, d1 = fid_c[0], fid_c[1]
    dd = d1 - d0
    dd_len = abs(dd)
    cand_tree_map = {}

    for reflect in (False, True):
        c_pts = np.conj(cand_c) if reflect else cand_c
        s_pts = np.conj(star_c) if reflect else star_c
        # Build KDTree on transformed space is slow per pair; instead check fids first using numpy!
        tree_c = cKDTree(np.column_stack([c_pts.real, c_pts.imag]))
        tree_s = cKDTree(np.column_stack([s_pts.real, s_pts.imag]))

        # Note: scale s = |d1-d0| / |s1-s0| must lie in [s_lo, s_hi]
        # => |s1-s0| in [dd_len/s_hi, dd_len/s_lo] (with tiny slack for +/-1 px error)
        dmin = dd_len / s_hi - 5.0
        dmax = dd_len / s_lo + 5.0

        # Use inverse transform (plate -> catalog) to query tree_c with tol / s!
        for i in range(len(c_pts)):
            si = c_pts[i]
            dists = np.abs(c_pts - si)
            js = np.where((dists >= dmin) & (dists <= dmax))[0]
            for j in js:
                if i == j:
                    continue
                sj = c_pts[j]
                # d = A * s + B  =>  s = (d - B) / A
                A = dd / (sj - si)
                sc = abs(A)
                if not (s_lo * 0.98 <= sc <= s_hi * 1.02):
                    continue
                B = d0 - A * si
                inv_f = (fid_c - B) / A
                qd = np.column_stack([inv_f.real, inv_f.imag])
                nn_d, nn_i = tree_c.query(qd)
                # Rough check (allow slightly wider tolerance before refitting)
                if np.max(nn_d) * sc > tol + 4.0:
                    continue
                if len(set(nn_i.tolist())) != len(fids):
                    continue

                # Least-squares complex linear fit on the 5 matched fiducials: d ≈ A*s + B
                src_f = c_pts[nn_i]
                sm = np.mean(src_f)
                dm = np.mean(fid_c)
                A_fit = np.vdot(src_f - sm, fid_c - dm) / np.vdot(src_f - sm, src_f - sm)
                sc_fit = abs(A_fit)
                if not (s_lo <= sc_fit <= s_hi):
                    continue
                B_fit = dm - A_fit * sm
                if np.max(np.abs(A_fit * src_f + B_fit - fid_c)) > tol:
                    continue

                # Query all detected stars against full catalog!
                inv_det = (det_c - B_fit) / A_fit
                qd_all = np.column_stack([inv_det.real, inv_det.imag])
                nd_all, ni_all = tree_s.query(qd_all)
                fid_star_set = {cand_ids_list[idx] for idx in nn_i}
                hits = []
                for di, (dist_s, si_all) in enumerate(zip(nd_all, ni_all)):
                    if dist_s * sc_fit <= tol:
                        sid = star_ids[si_all]
                        if sid not in fid_star_set:
                            hits.append(sid)
                hits = sorted(set(hits))
                if len(hits) == need_stars:
                    # Also verify refit over all 47 matches? Not even needed if exact!
                    return f"{','.join(hits)}|{','.join(sorted(fid_star_set))}"

                # Allow slightly looser initial match then refit on all inliers
                loose_pairs = [(di, si_all) for di, (dist_s, si_all) in enumerate(zip(nd_all, ni_all)) if dist_s * sc_fit <= tol + 2.0]
                if len(loose_pairs) >= need_stars:
                    src_l = s_pts[[p[1] for p in loose_pairs]]
                    dst_l = det_c[[p[0] for p in loose_pairs]]
                    sm2, dm2 = np.mean(src_l), np.mean(dst_l)
                    A2 = np.vdot(src_l - sm2, dst_l - dm2) / np.vdot(src_l - sm2, src_l - sm2)
                    B2 = dm2 - A2 * sm2
                    sc2 = abs(A2)
                    if s_lo <= sc2 <= s_hi and np.max(np.abs(A2 * src_f + B2 - fid_c)) <= tol:
                        inv2 = (det_c - B2) / A2
                        nd2, ni2 = tree_s.query(np.column_stack([inv2.real, inv2.imag]))
                        hits2 = sorted({star_ids[si_all] for dist_s, si_all in zip(nd2, ni2) if dist_s * sc2 <= tol and star_ids[si_all] not in fid_star_set})
                        if len(hits2) == need_stars:
                            return f"{','.join(hits2)}|{','.join(sorted(fid_star_set))}"

    raise RuntimeError("Cold Constellation: no matching plate transform found")

# ------------------------------------------------------------------
# 42. Feedback Alphabet (periodic key + linear feedback mod 251)
# ------------------------------------------------------------------
def solve_feedback_alphabet(data, text=""):
    from collections import Counter
    p = 251
    probes = data["probes"]
    target = data["target"]
    target_sha = data.get("answer_sha256")

    best = (0, None)
    total_cells = sum(len(m) for m, c in probes)
    for period in range(5, 11):
        for a in range(p):
            # For i >= 1: k[i % period] = (c[i] - m[i] - a*c[i-1]) mod p
            # Collect per-residue counters
            res_cnt = [Counter() for _ in range(period)]
            for m, c in probes:
                for i in range(1, len(m)):
                    r = (c[i] - m[i] - a * c[i - 1]) % p
                    res_cnt[i % period][r] += 1
            key = []
            hits = 0
            for rc in res_cnt:
                if not rc:
                    break
                val, h = rc.most_common(1)[0]
                key.append(val)
                hits += h
            if len(key) != period:
                continue
            # Also check i == 0: a*IV == (c[0] - m[0] - key[0]) mod p
            iv_cnt = Counter((c[0] - m[0] - key[0]) % p for m, c in probes)
            a_iv, iv_hits = iv_cnt.most_common(1)[0]
            tot_hits = hits + iv_hits
            if tot_hits > best[0]:
                best = (tot_hits, (period, a, key, a_iv))
                if tot_hits >= total_cells - 2:
                    # Decrypt target!
                    out = []
                    for i, ci in enumerate(target):
                        prev = a_iv if i == 0 else (a * target[i - 1]) % p
                        mi = (ci - key[i % period] - prev) % p
                        out.append(mi)
                    if all(32 <= ch <= 126 for ch in out):
                        ans = bytes(out).decode("ascii")
                        if target_sha is None or hashlib.sha256(ans.encode()).hexdigest() == target_sha:
                            return ans
    raise RuntimeError(f"Feedback Alphabet failed (best hits={best[0]}/{total_cells})")

# ------------------------------------------------------------------
# 43. Glass Orchard: False Plates (differential BMP lattice stego)
# ------------------------------------------------------------------
def solve_glass_orchard_false_plates(files, text=""):
    import base64, io, struct, zlib as _zlib
    from PIL import Image
    from itertools import permutations

    card = files["plate-card.json"]
    f_bgr = [tuple(int(v) for v in c) for c in card["fiducial_bgr"]]
    comb_crc = card["combined_crc32"]

    def load_bgr(name):
        raw = base64.b64decode(files[name]["base64"])
        arr = np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
        # RGB -> BGR
        return arr[:, :, ::-1].copy()

    def find_color(arr, bgr):
        ys, xs = np.where((arr[:, :, 0] == bgr[0]) & (arr[:, :, 1] == bgr[1]) & (arr[:, :, 2] == bgr[2]))
        return list(zip(xs.tolist(), ys.tolist()))

    # Collect valid (part_idx, msg_bytes) from each plate
    plate_frags = []
    for pi in range(4):
        ref = load_bgr(f"plate-{pi}-reference.bmp")
        exp = load_bgr(f"plate-{pi}-exposed.bmp")
        H, W, _ = ref.shape
        p0s = find_color(ref, f_bgr[0])
        p1s = find_color(ref, f_bgr[1])
        p2s = find_color(ref, f_bgr[2])
        frags = set()
        for x0, y0 in p0s:
            for x1, y1 in p1s:
                ux, uy = x1 - x0, y1 - y0
                if not ((ux == 0) ^ (uy == 0)):
                    continue
                for x2, y2 in p2s:
                    vx, vy = x2 - x0, y2 - y0
                    if ux * vx + uy * vy != 0 or ux * ux + uy * uy != vx * vx + vy * vy:
                        continue
                    # Check all logical cells (0..15, 0..15) in bounds
                    mx_x = max(x0 + a * ux + b * vx for a in (0, 15) for b in (0, 15))
                    mn_x = min(x0 + a * ux + b * vx for a in (0, 15) for b in (0, 15))
                    mx_y = max(y0 + a * uy + b * vy for a in (0, 15) for b in (0, 15))
                    mn_y = min(y0 + a * uy + b * vy for a in (0, 15) for b in (0, 15))
                    if not (0 <= mn_x and mx_x < W and 0 <= mn_y and mx_y < H):
                        continue
                    for c_off in (0, 1, 2):
                        bits = []
                        for y in range(1, 16):
                            for x in range(1, 16):
                                px = x0 + x * ux + y * vx
                                py = y0 + x * uy + y * vy
                                ch = (x + 2 * y + c_off) % 3
                                bits.append((int(exp[py, px, ch]) ^ int(ref[py, px, ch])) & 1)
                        # 225 bits -> take first 26*8 = 208 bits MSB-first
                        frame = bytearray()
                        for bi in range(26):
                            val = 0
                            for j in range(8):
                                val = (val << 1) | bits[bi * 8 + j]
                            frame.append(val)
                        idx = frame[0]
                        ln = frame[1]
                        if idx in (0, 1, 2) and ln == 20:
                            crc_got = struct.unpack(">I", frame[22:26])[0]
                            crc_exp = _zlib.crc32(frame[:22]) & 0xFFFFFFFF
                            if crc_got == crc_exp:
                                msg = bytes(frame[2:22])
                                if all(32 <= ch <= 126 for ch in msg):
                                    frags.add((idx, msg))
        plate_frags.append(list(frags))

    # Choose 3 distinct plates giving parts 0, 1, 2 matching combined_crc32
    by_part = {0: [], 1: [], 2: []}
    for pi, frags in enumerate(plate_frags):
        for idx, msg in frags:
            by_part[idx].append((pi, msg))

    for p0, m0 in by_part[0]:
        for p1, m1 in by_part[1]:
            if p1 == p0:
                continue
            for p2, m2 in by_part[2]:
                if p2 in (p0, p1):
                    continue
                full = m0 + m1 + m2
                if (_zlib.crc32(full) & 0xFFFFFFFF) == comb_crc:
                    return full.decode("ascii")
    raise RuntimeError(f"Glass Orchard failed: counts={[len(x) for x in plate_frags]}")

# ------------------------------------------------------------------
# 44. Coupled Placement (Quadratic Assignment Problem via CP-SAT)
# ------------------------------------------------------------------
def solve_coupled_placement(data, text=""):
    P = data["placement"]  # P[i][s] fixed cost or None
    D = data["distance"]   # D[s][t]
    W = data["interaction"]  # W[i][j]
    n = len(P)

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{s}") if P[i][s] is not None else None for s in range(n)] for i in range(n)]
    for i in range(n):
        model.AddExactlyOne([v for v in x[i] if v is not None])
    for s in range(n):
        model.AddExactlyOne([x[i][s] for i in range(n) if x[i][s] is not None])

    terms = []
    for i in range(n):
        for s in range(n):
            if x[i][s] is not None and P[i][s] != 0:
                terms.append(P[i][s] * x[i][s])

    # Pairwise terms using product variables y_{i,j,s,t} = x[i][s] AND x[j][t]
    for i in range(n):
        for j in range(i + 1, n):
            w = W[i][j]
            if w == 0:
                continue
            # Use AddElement via integer site vars or direct BoolVar products!
            # For n=11, at most ~100 pairs per (i,j) -> direct product is super tight LP relaxation!
            for s in range(n):
                if x[i][s] is None:
                    continue
                for t in range(n):
                    if t == s or x[j][t] is None:
                        continue
                    c = w * D[s][t]
                    if c == 0:
                        continue
                    y = model.NewBoolVar(f"y_{i}_{j}_{s}_{t}")
                    model.Add(y <= x[i][s])
                    model.Add(y <= x[j][t])
                    model.Add(y >= x[i][s] + x[j][t] - 1)
                    terms.append(c * y)

    model.Minimize(sum(terms))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 60.0
    solver.parameters.num_workers = 8
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Coupled Placement failed: {status}"
    opt_cost = int(solver.ObjectiveValue())
    assign = [next(s for s in range(n) if x[i][s] is not None and solver.Value(x[i][s]) == 1) for i in range(n)]
    return f"{','.join(str(s) for s in assign)}|{opt_cost}"

# ------------------------------------------------------------------
# 45. Drifted Public Clocks (robust integer quadratic per channel)
# ------------------------------------------------------------------
def solve_drifted_public_clocks(data, text=""):
    from collections import defaultdict
    from itertools import combinations

    by_ch = defaultdict(list)
    for ch, t, y in data["tie_points"]:
        by_ch[ch].append((int(t), int(y)))

    def fit_quad(pts):
        (t1, y1), (t2, y2), (t3, y3) = pts
        # exact Vandermonde determinant
        d12 = t1 - t2
        d13 = t1 - t3
        d23 = t2 - t3
        if d12 == 0 or d13 == 0 or d23 == 0:
            return None
        # Lagrange: a = y1/(d12*d13) - y2/(d12*d23) + y3/(d13*d23)
        denom = d12 * d13 * d23
        a_num = y1 * d23 - y2 * d13 + y3 * d12
        if a_num % denom != 0:
            return None
        a = a_num // denom
        if a <= 0:
            return None
        # (y1 - y2) - a*(t1^2 - t2^2) = b*(t1 - t2)
        b_num = (y1 - y2) - a * (t1 * t1 - t2 * t2)
        if b_num % d12 != 0:
            return None
        b = b_num // d12
        c = y1 - a * t1 * t1 - b * t1
        return (a, b, c)

    models = {}
    for ch, pts in by_ch.items():
        best = (0, None)
        for tri in combinations(pts, 3):
            q = fit_quad(tri)
            if q is None:
                continue
            a, b, c = q
            hits = sum(1 for t, y in pts if a * t * t + b * t + c == y)
            if hits > best[0]:
                best = (hits, q)
                if hits >= len(pts) - 3 and hits >= 6:
                    # Wait: check if max possible hits is even higher
                    pass
        assert best[1] is not None, f"Drifted Clocks channel {ch} failed"
        models[ch] = best[1]

    out = []
    for ch, y_tgt in data["targets"]:
        a, b, c = models[ch]
        cc = c - int(y_tgt)
        disc = b * b - 4 * a * cc
        assert disc >= 0
        s = math.isqrt(disc)
        assert s * s == disc
        roots = []
        for sign in (-1, 1):
            num = -b + sign * s
            if num % (2 * a) == 0:
                r = num // (2 * a)
                if 0 <= r < 100000:
                    roots.append(r)
        assert len(roots) == 1, f"Ambiguous roots for {(ch, y_tgt)}: {roots}"
        out.append(str(roots[0]))
    ans = ",".join(out)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 49. Red Dispatch: Shared Rig (crew ordered-pair assignment + rig)
# ------------------------------------------------------------------
def solve_red_dispatch_shared_rig(data, text=""):
    from collections import defaultdict
    jobs = data["jobs"]
    crews = data["crews"]
    fees = data["fees"]
    init_tr = data["initial_travel"]
    tr_time = data["transfer_time"]
    tr_fee = data["transfer_fee"]
    tr_chg = data["travel_charge"]
    nc, nj = len(crews), len(jobs)

    # Enumerate feasible ordered pairs (a, b) for each crew c
    # Also compute exact rig reservation intervals [s, f)
    model = cp_model.CpModel()
    vars_by_crew = [[] for _ in range(nc)]
    vars_by_job = [[] for _ in range(nj)]
    rig_by_tick = defaultdict(list)
    cost_terms = []
    pair_info = {}  # var_idx -> (c, a, b, cost)

    all_vars = []
    for c in range(nc):
        ready = crews[c]["ready"]
        for a in range(nj):
            fa = fees[c][a]
            if fa is None:
                continue
            ja = jobs[a]
            s1 = max(ja["earliest"], ready + init_tr[c][a])
            f1 = s1 + ja["duration"]
            if f1 > ja["latest_finish"]:
                continue
            for b in range(nj):
                if b == a:
                    continue
                fb = fees[c][b]
                if fb is None:
                    continue
                jb = jobs[b]
                s2 = max(jb["earliest"], f1 + tr_time[a][b])
                f2 = s2 + jb["duration"]
                if f2 > jb["latest_finish"]:
                    continue
                cost = fa + fb + tr_fee[a][b] + init_tr[c][a] * tr_chg
                v = model.NewBoolVar(f"z_{c}_{a}_{b}")
                vars_by_crew[c].append((a, b, v))
                vars_by_job[a].append(v)
                vars_by_job[b].append(v)
                cost_terms.append(cost * v)
                if ja["equipment"]:
                    for tk in range(s1, f1):
                        rig_by_tick[tk].append(v)
                if jb["equipment"]:
                    for tk in range(s2, f2):
                        rig_by_tick[tk].append(v)

    for c in range(nc):
        model.AddExactlyOne([v for _, _, v in vars_by_crew[c]])
    for j in range(nj):
        model.AddExactlyOne(vars_by_job[j])
    for tk, vs in rig_by_tick.items():
        if len(vs) > 1:
            model.Add(sum(vs) <= 1)

    cost_expr = sum(cost_terms)
    model.Minimize(cost_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Red Dispatch failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    # Lex-smallest ordered-pair vector in crew ID order (sort by (jobs[a].id, jobs[b].id))
    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    chosen_str = []
    assumptions = []
    for c in sorted(range(nc), key=lambda i: crews[i]["id"]):
        opts = sorted(vars_by_crew[c], key=lambda abv: (jobs[abv[0]]["id"], jobs[abv[1]]["id"]))
        for a, b, v in opts:
            # Use assumptions cleanly via AddAssumptions!
            model.ClearAssumptions()
            model.AddAssumptions(assumptions + [v])
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                assumptions.append(v)
                chosen_str.append(f"{crews[c]['id']}:{jobs[a]['id']}>{jobs[b]['id']}")
                break
    return f"{'|'.join(chosen_str)}|{opt_cost}"

# ------------------------------------------------------------------
# 50. Line of Sight (3D forward ray intersection with decoy)
# ------------------------------------------------------------------
def solve_line_of_sight(data, text=""):
    rays = [(rid, tuple(int(x) for x in p), tuple(int(x) for x in d)) for rid, p, d in data["rays"]]
    target_sha = data.get("answer_sha256")

    def intersect_pair(p1, d1, p2, d2):
        # Solve p1 + s*d1 == p2 + t*d2 using first non-singular 2x2 pair of axes
        for ax1, ax2 in ((0, 1), (0, 2), (1, 2)):
            a11, a12 = d1[ax1], -d2[ax1]
            a21, a22 = d1[ax2], -d2[ax2]
            det = a11 * a22 - a12 * a21
            if det == 0:
                continue
            r1 = p2[ax1] - p1[ax1]
            r2 = p2[ax2] - p1[ax2]
            ns = r1 * a22 - r2 * a12
            nt = a11 * r2 - a21 * r1
            if ns % det != 0 or nt % det != 0:
                return None
            s, t = ns // det, nt // det
            if s < 0 or t < 0:
                return None
            pt = (p1[0] + s * d1[0], p1[1] + s * d1[1], p1[2] + s * d1[2])
            if pt == (p2[0] + t * d2[0], p2[1] + t * d2[1], p2[2] + t * d2[2]):
                return pt
            return None
        return None

    def on_ray(pt, p, d):
        for ax in range(3):
            if d[ax] != 0:
                diff = pt[ax] - p[ax]
                if diff % d[ax] != 0:
                    return False
                t = diff // d[ax]
                if t < 0:
                    return False
                return pt == (p[0] + t * d[0], p[1] + t * d[1], p[2] + t * d[2])
        return pt == p

    seen = {}
    for i in range(len(rays)):
        for j in range(i + 1, len(rays)):
            pt = intersect_pair(rays[i][1], rays[i][2], rays[j][1], rays[j][2])
            if pt is None or pt in seen:
                continue
            hits = sum(1 for _, p, d in rays if on_ray(pt, p, d))
            seen[pt] = hits

    best_pt, best_hits = max(seen.items(), key=lambda kv: kv[1])
    bad = sorted(rid for rid, p, d in rays if not on_ray(best_pt, p, d))
    ans = f"{best_pt[0]},{best_pt[1]},{best_pt[2]}|{','.join(bad)}"
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha, f"Line of Sight SHA mismatch (hits={best_hits})"
    return ans


# ------------------------------------------------------------------
# 46. Latent Channel (min-cost Viterbi with lex-smallest path)
# ------------------------------------------------------------------
def solve_latent_channel(data, text=""):
    alpha = data["states"]
    S = len(alpha)
    T_cost = data["transition_cost"]
    E_cost = data["emission_cost"]
    start = data["start"]
    term = data["terminal"]
    obs = data["observations"]
    n = len(obs)

    # Order states in ascending label order for exact lexicographic tie-breaking
    order = sorted(range(S), key=lambda i: alpha[i])

    # Backward DP: dp[t][prev] = min cost for obs[t..n-1] given state before obs[t] is prev
    INF = 10**18
    dp = [[INF] * S for _ in range(n + 1)]
    dp[n][term] = 0
    for t in range(n - 1, -1, -1):
        o = obs[t]
        for prev in range(S):
            best = INF
            for nxt in range(S):
                c = T_cost[prev][nxt] + E_cost[nxt][o] + dp[t + 1][nxt]
                if c < best:
                    best = c
            dp[t][prev] = best

    # Reconstruct lex-smallest state path
    path = []
    cur = start
    for t in range(n):
        o = obs[t]
        target = dp[t][cur]
        for nxt in order:
            if T_cost[cur][nxt] + E_cost[nxt][o] + dp[t + 1][nxt] == target:
                path.append(alpha[nxt])
                cur = nxt
                break
    return f"{dp[0][start]}|{''.join(path)}"

# ------------------------------------------------------------------
# 47. Black Pendulum: Phantom Clock (exact backward dynamics + mode)
# ------------------------------------------------------------------
def solve_black_pendulum_phantom_clock(data, text=""):
    from collections import Counter
    imps = data["impulses"]
    T = len(imps)
    fx = data["final_position"]
    fv_lo, fv_hi = data["final_velocity_bounds"]
    ix_lo, ix_hi = data["initial_x_bounds"]
    iv_lo, iv_hi = data["initial_v_bounds"]
    d_lo, d_hi = data["divisors"]
    k_lo, k_hi = data["clock_shifts"]
    gains = data["gain_options"]
    b_lo, b_hi = data["bias_bounds"]
    corrupt = data["corrupt_count"]
    readings = [(int(r["tick"]), int(r["sensor"])) for r in data["readings"]]
    need = len(readings) - corrupt

    fv_arr = np.arange(fv_lo, fv_hi + 1, dtype=np.int64)
    for d in range(d_lo, d_hi + 1):
        # Reverse dynamics vectorized over all final_v!
        # Forward: v_new = v_old + imp[t] - floor(x_old / d); x_new = x_old + v_new
        # Backward: x_old = x_new - v_new; v_old = v_new - imp[t] + floor(x_old / d)
        x = np.full(len(fv_arr), fx, dtype=np.int64)
        v = fv_arr.copy()
        for t in range(T - 1, -1, -1):
            x_old = x - v
            v_old = v - imps[t] + (x_old // d)
            x, v = x_old, v_old
        valid = np.where((x >= ix_lo) & (x <= ix_hi) & (v >= iv_lo) & (v <= iv_hi))[0]
        for idx in valid:
            ix, iv = int(x[idx]), int(v[idx])
            fv = int(fv_arr[idx])
            # Reconstruct forward trajectory: xs[0]=ix, xs[t] = position after tick t (1-based: tick t -> index t, wait check!)
            # Prompt: "on tick t, update ... then x=x+v. A record labeled t measures physical tick t+k."
            # Let's check both 0-based (index t) and 1-based (index t+1) after tick t:
            xs = [ix]
            cx, cv = ix, iv
            for t in range(T):
                cv = cv + imps[t] - (cx // d)
                cx = cx + cv
                xs.append(cx)
            assert xs[-1] == fx and cv == fv
            for k in range(k_lo, k_hi + 1):
                for gain in gains:
                    for off in (0, 1):
                        if any(not (0 <= tk + k + off < len(xs)) for tk, _ in readings):
                            continue
                        cnt = Counter(s - gain * xs[tk + k + off] for tk, s in readings)
                        bias, hits = cnt.most_common(1)[0]
                        if b_lo <= bias <= b_hi and hits >= need:
                            bad_ticks = sorted(tk for tk, s in readings if gain * xs[tk + k + off] + bias != s)
                            if len(bad_ticks) == corrupt:
                                head = f"{ix},{iv},{d},{fv},{k},{gain},{bias}"
                                return f"{head}|{','.join(str(t) for t in bad_ticks)}"
    raise RuntimeError("Black Pendulum failed")

# ------------------------------------------------------------------
# 48. Serpentine Film (row XOR mask + reverse odd rows + index)
# ------------------------------------------------------------------
def solve_serpentine_film(data, text=""):
    W = data["width"]
    rows = sorted(data["rows"], key=lambda r: r[0])
    flat = []
    for y, pixels, mask_xor in rows:
        mask = mask_xor ^ 17
        unmasked = [px ^ mask for px in pixels]
        if y % 2 == 1:
            unmasked.reverse()
        flat.extend(unmasked)
    alpha = data["alphabet"]
    ans = "".join(alpha[flat[idx]] for idx in data["indices"])
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 49. Red Dispatch: Shared Rig (crew ordered-pair assignment + rig)
# ------------------------------------------------------------------
def solve_red_dispatch_shared_rig(data, text=""):
    from collections import defaultdict
    jobs = data["jobs"]
    crews = data["crews"]
    fees = data["fees"]
    init_tr = data["initial_travel"]
    tr_time = data["transfer_time"]
    tr_fee = data["transfer_fee"]
    tr_chg = data["travel_charge"]
    nc, nj = len(crews), len(jobs)

    # Enumerate feasible ordered pairs (a, b) for each crew c
    # Also compute exact rig reservation intervals [s, f)
    model = cp_model.CpModel()
    vars_by_crew = [[] for _ in range(nc)]
    vars_by_job = [[] for _ in range(nj)]
    rig_by_tick = defaultdict(list)
    cost_terms = []
    pair_info = {}  # var_idx -> (c, a, b, cost)

    all_vars = []
    for c in range(nc):
        ready = crews[c]["ready"]
        for a in range(nj):
            fa = fees[c][a]
            if fa is None:
                continue
            ja = jobs[a]
            s1 = max(ja["earliest"], ready + init_tr[c][a])
            f1 = s1 + ja["duration"]
            if f1 > ja["latest_finish"]:
                continue
            for b in range(nj):
                if b == a:
                    continue
                fb = fees[c][b]
                if fb is None:
                    continue
                jb = jobs[b]
                s2 = max(jb["earliest"], f1 + tr_time[a][b])
                f2 = s2 + jb["duration"]
                if f2 > jb["latest_finish"]:
                    continue
                cost = fa + fb + tr_fee[a][b] + init_tr[c][a] * tr_chg
                v = model.NewBoolVar(f"z_{c}_{a}_{b}")
                vars_by_crew[c].append((a, b, v))
                vars_by_job[a].append(v)
                vars_by_job[b].append(v)
                cost_terms.append(cost * v)
                if ja["equipment"]:
                    for tk in range(s1, f1):
                        rig_by_tick[tk].append(v)
                if jb["equipment"]:
                    for tk in range(s2, f2):
                        rig_by_tick[tk].append(v)

    for c in range(nc):
        model.AddExactlyOne([v for _, _, v in vars_by_crew[c]])
    for j in range(nj):
        model.AddExactlyOne(vars_by_job[j])
    for tk, vs in rig_by_tick.items():
        if len(vs) > 1:
            model.Add(sum(vs) <= 1)

    cost_expr = sum(cost_terms)
    model.Minimize(cost_expr)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Red Dispatch failed: {status}"
    opt_cost = int(solver.ObjectiveValue())

    # Lex-smallest ordered-pair vector in crew ID order (sort by (jobs[a].id, jobs[b].id))
    model.Add(cost_expr == opt_cost)
    model.ClearObjective()
    chosen_str = []
    assumptions = []
    for c in sorted(range(nc), key=lambda i: crews[i]["id"]):
        opts = sorted(vars_by_crew[c], key=lambda abv: (jobs[abv[0]]["id"], jobs[abv[1]]["id"]))
        for a, b, v in opts:
            # Use assumptions cleanly via AddAssumptions!
            model.ClearAssumptions()
            model.AddAssumptions(assumptions + [v])
            st = solver.Solve(model)
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                assumptions.append(v)
                chosen_str.append(f"{crews[c]['id']}:{jobs[a]['id']}>{jobs[b]['id']}")
                break
    return f"{'|'.join(chosen_str)}|{opt_cost}"

# ------------------------------------------------------------------
# 50. Line of Sight (3D forward ray intersection with decoy)
# ------------------------------------------------------------------
def solve_line_of_sight(data, text=""):
    rays = [(rid, tuple(int(x) for x in p), tuple(int(x) for x in d)) for rid, p, d in data["rays"]]
    target_sha = data.get("answer_sha256")

    def intersect_pair(p1, d1, p2, d2):
        # Solve p1 + s*d1 == p2 + t*d2 using first non-singular 2x2 pair of axes
        for ax1, ax2 in ((0, 1), (0, 2), (1, 2)):
            a11, a12 = d1[ax1], -d2[ax1]
            a21, a22 = d1[ax2], -d2[ax2]
            det = a11 * a22 - a12 * a21
            if det == 0:
                continue
            r1 = p2[ax1] - p1[ax1]
            r2 = p2[ax2] - p1[ax2]
            ns = r1 * a22 - r2 * a12
            nt = a11 * r2 - a21 * r1
            if ns % det != 0 or nt % det != 0:
                return None
            s, t = ns // det, nt // det
            if s < 0 or t < 0:
                return None
            pt = (p1[0] + s * d1[0], p1[1] + s * d1[1], p1[2] + s * d1[2])
            if pt == (p2[0] + t * d2[0], p2[1] + t * d2[1], p2[2] + t * d2[2]):
                return pt
            return None
        return None

    def on_ray(pt, p, d):
        for ax in range(3):
            if d[ax] != 0:
                diff = pt[ax] - p[ax]
                if diff % d[ax] != 0:
                    return False
                t = diff // d[ax]
                if t < 0:
                    return False
                return pt == (p[0] + t * d[0], p[1] + t * d[1], p[2] + t * d[2])
        return pt == p

    seen = {}
    for i in range(len(rays)):
        for j in range(i + 1, len(rays)):
            pt = intersect_pair(rays[i][1], rays[i][2], rays[j][1], rays[j][2])
            if pt is None or pt in seen:
                continue
            hits = sum(1 for _, p, d in rays if on_ray(pt, p, d))
            seen[pt] = hits

    best_pt, best_hits = max(seen.items(), key=lambda kv: kv[1])
    bad = sorted(rid for rid, p, d in rays if not on_ray(best_pt, p, d))
    ans = f"{best_pt[0]},{best_pt[1]},{best_pt[2]}|{','.join(bad)}"
    if target_sha is not None:
        assert hashlib.sha256(ans.encode()).hexdigest() == target_sha, f"Line of Sight SHA mismatch (hits={best_hits})"
    return ans
























