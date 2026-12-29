import hashlib, json, math, re, random
import numpy as np
from ortools.sat.python import cp_model
from collections import Counter, defaultdict

# ------------------------------------------------------------------
# 78. Ghost Instrument: Coupled Sensors (fast RANSAC on A + verify B)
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

    def b_to_canon(bf):
        out = [0] * nf
        for bi, ci in enumerate(perm):
            out[ci] = bf[bi]
        return out

    # Step 2: recover (gain, bias) from gain_calibration
    q = cal["quantum"]
    g_cal = cal["gain_calibration"]
    g_need = len(g_cal) - cal["gain_faults"]
    b_lo, b_hi = cal["bias_bounds"]
    found_gb = None
    for gain in cal["gain_options"]:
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

    # Also find ALL valid (gain, bias) pairs in case one had ties
    gb_cands = []
    for g in cal["gain_options"]:
        events = []
        for row in g_cal:
            lvl, rdg = row["level"], row["reading"]
            lo = max(b_lo, rdg - g * lvl)
            hi = min(b_hi, rdg + q - 1 - g * lvl)
            if lo <= hi:
                events.append((lo, 1))
                events.append((hi + 1, -1))
        events.sort()
        cur = 0
        prev = None
        for pos, delta in events:
            if cur >= g_need and prev is not None and pos > prev:
                for b_val in range(prev, pos):
                    gb_cands.append((g, b_val))
            cur += delta
            prev = pos

    rows_a = ins_a["rows"]
    rows_b = ins_b["rows"]
    need_a = len(rows_a) - ins_a["bad_count"]
    need_b = len(rows_b) - ins_b["bad_count"]

    Xa = np.array([[1] + r["features"] for r in rows_a], dtype=np.float64)
    ya = np.array([r["reading"] for r in rows_a], dtype=np.float64)
    Xa_i = np.array([[1] + r["features"] for r in rows_a], dtype=np.int64)
    ya_i = np.array([r["reading"] for r in rows_a], dtype=np.int64)

    Xb_i = np.array([[1] + b_to_canon(r["features"]) for r in rows_b], dtype=np.int64)
    yb_i = np.array([r["reading"] for r in rows_b], dtype=np.int64)

    # First try B via RANSAC (instrument B has 73/110 = 66% inliers -> probability all 9 clean = (0.66)^9 = 2.4% -> ~40 trials!)
    # That's 50x faster than sampling A!!
    rng = random.Random(42)
    Xb = Xb_i.astype(np.float64)
    for g, b_val in gb_cands:
        yb_mid = (yb_i.astype(np.float64) + (q - 1) / 2.0 - b_val) / g
        for _ in range(1500):
            idxs = rng.sample(range(len(rows_b)), nf + 1)
            M = Xb[idxs]
            if abs(np.linalg.det(M)) < 1e-3:
                continue
            sol = np.linalg.solve(M, yb_mid[idxs])
            cv = np.rint(sol).astype(np.int64)
            if np.max(np.abs(cv)) > 27:
                continue
            # Check exact hits on A and B!
            preds_a = Xa_i @ cv
            if int(np.sum(preds_a == ya_i)) == need_a:
                preds_b = g * (Xb_i @ cv) + b_val
                if int(np.sum((preds_b >= yb_i) & (preds_b < yb_i + q))) == need_b:
                    bad_ids = sorted(
                        [rows_a[i]["id"] for i in range(len(rows_a)) if preds_a[i] != ya_i[i]] +
                        [rows_b[i]["id"] for i in range(len(rows_b)) if not (yb_i[i] <= preds_b[i] < yb_i[i] + q)]
                    )
                    return f"{','.join(str(int(v)) for v in cv)}|{','.join(str(v) for v in perm)}|{g},{b_val}|{','.join(bad_ids)}"

    # Fallback: sample A directly (9 exact equations, (23/48)^9 ~ 1/700!)
    # Fast exact check: for ~20000 trials in NumPy = ~0.3 seconds!
    seen_cv = set()
    for _ in range(25000):
        idxs = rng.sample(range(len(rows_a)), nf + 1)
        M = Xa[idxs]
        if abs(np.linalg.det(M)) < 1e-3:
            continue
        sol = np.linalg.solve(M, ya[idxs])
        cv = np.rint(sol).astype(np.int64)
        if np.max(np.abs(cv)) > 27:
            continue
        tcv = tuple(cv.tolist())
        if tcv in seen_cv:
            continue
        seen_cv.add(tcv)
        preds_a = Xa_i @ cv
        if int(np.sum(preds_a == ya_i)) != need_a:
            continue
        for g, b_val in gb_cands:
            preds_b = g * (Xb_i @ cv) + b_val
            if int(np.sum((preds_b >= yb_i) & (preds_b < yb_i + q))) == need_b:
                bad_ids = sorted(
                    [rows_a[i]["id"] for i in range(len(rows_a)) if preds_a[i] != ya_i[i]] +
                    [rows_b[i]["id"] for i in range(len(rows_b)) if not (yb_i[i] <= preds_b[i] < yb_i[i] + q)]
                )
                return f"{','.join(str(int(v)) for v in cv)}|{','.join(str(v) for v in perm)}|{g},{b_val}|{','.join(bad_ids)}"

    # Final exact note: print info if failed
    raise RuntimeError(f"Ghost Instrument RANSAC failed (gb_cands={len(gb_cands)}, seen_a={len(seen_cv)})")

# ------------------------------------------------------------------
# 79. Adjacent Powers (p(p^k(x)) = p^(k+1)(x))
# ------------------------------------------------------------------
def solve_adjacent_powers(data, text=""):
    rev = {z: y for x, y, z in data["probes"]}
    ans = ",".join(str(rev[t]) for t in data["target"])
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 83. Causal Order (poset + linear positional moments via CP-SAT)
# ------------------------------------------------------------------
def solve_causal_order(data, text=""):
    import zlib as _zlib
    events = data["events"]
    n = len(events)
    model = cp_model.CpModel()
    pos = {ev: model.NewIntVar(0, n - 1, ev) for ev in events}
    model.AddAllDifferent(list(pos.values()))
    for a, b in data["precedence"]:
        model.Add(pos[a] < pos[b])
    for grp in data["groups"]:
        ms = sorted(grp["members"])
        model.Add(sum(pos[m] for m in ms) == grp["slot_sum"])
        model.Add(sum((i + 1) * pos[m] for i, m in enumerate(ms)) == grp["weighted"])

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    for _ in range(20):
        st = solver.Solve(model)
        assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), "Causal Order failed"
        order = sorted(events, key=lambda e: int(solver.Value(pos[e])))
        ans = ",".join(order)
        if (_zlib.crc32(ans.encode("ascii")) & 0xFFFFFFFF) == data["order_crc32"]:
            return ans
        # Block this solution
        diffs = []
        for e in events:
            val = int(solver.Value(pos[e]))
            b = model.NewBoolVar(f"blk_{e}_{len(model.Proto().constraints)}")
            model.Add(pos[e] != val).OnlyEnforceIf(b)
            model.Add(pos[e] == val).OnlyEnforceIf(b.Not())
            diffs.append(b)
        model.AddBoolOr(diffs)
    raise RuntimeError("Causal Order CRC mismatch")

# ------------------------------------------------------------------
# 84. Subset Transcript (34-bit MITM subset sum with count + cubes)
# ------------------------------------------------------------------
def solve_subset_transcript(data, text=""):
    ws = data["weights"]
    t_sum = data["sum"]
    t_chk = data["check"]
    n = len(ws)
    target_k = 15
    m = re.search(r"exactly\s+(\d+)\s+set bits", text, re.I)
    if m:
        target_k = int(m.group(1))
    cubes = [(i + 1) ** 3 for i in range(n)]
    half = n // 2

    # Build left dict: (cnt, w_sum) -> list of (cube_sum, mask)
    left = {}
    for mask in range(1 << half):
        cnt = mask.bit_count()
        if cnt > target_k:
            continue
        s = 0
        c = 0
        mm = mask
        while mm:
            lb = mm & -mm
            idx = lb.bit_length() - 1
            s += ws[idx]
            c += cubes[idx]
            mm ^= lb
        if s <= t_sum and c <= t_chk:
            key = (cnt, s, c)
            left[key] = mask

    rn = n - half
    for mask in range(1 << rn):
        cnt = mask.bit_count()
        need_k = target_k - cnt
        if need_k < 0 or need_k > half:
            continue
        s = 0
        c = 0
        mm = mask
        while mm:
            lb = mm & -mm
            idx = half + lb.bit_length() - 1
            s += ws[idx]
            c += cubes[idx]
            mm ^= lb
        need = (need_k, t_sum - s, t_chk - c)
        if need in left:
            full = left[need] | (mask << half)
            idxs = [i for i in range(n) if (full >> i) & 1]
            ans = ",".join(str(i) for i in idxs)
            if "answer_sha256" not in data or hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]:
                return ans
    raise RuntimeError("Subset Transcript failed")


# ------------------------------------------------------------------
# 80. Reordered Alphabet (permuted base32 alphabet + CRC32 records)
# ------------------------------------------------------------------
def solve_reordered_alphabet(files, text=""):
    import base64, zlib as _zlib
    card = files["card.json"]
    recs = files["records.json"]

    STD_B32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
    mapping = {}
    for ex in card["examples"]:
        std = base64.b32encode(bytes.fromhex(ex["raw"])).decode("ascii").rstrip("=")
        enc = ex["encoded"]
        assert len(std) == len(enc)
        for s_ch, e_ch in zip(std, enc):
            if e_ch in mapping:
                assert mapping[e_ch] == s_ch
            else:
                mapping[e_ch] = s_ch
    assert len(mapping) == 32, f"Missing alphabet chars: {len(mapping)}/32"

    # Keep CRC-valid records
    valid = {}
    for r in recs:
        if (_zlib.crc32(r["content"].encode("utf-8")) & 0xFFFFFFFF) == r["crc32"]:
            valid[r["order"]] = r["content"]
    full_enc = "".join(valid[k] for k in sorted(valid.keys()))
    std_full = "".join(mapping[c] for c in full_enc)
    pad = (-len(std_full)) % 8
    stream = base64.b32decode(std_full + "=" * pad)[: card["size"]]
    assert hashlib.sha256(stream).hexdigest() == card["archive_sha256"]
    m_slice = re.search(r"the (\d+) ASCII bytes at zero-based offset (\d+)", text)
    if m_slice:
        length, offset = int(m_slice.group(1)), int(m_slice.group(2))
        return stream[offset : offset + length].decode("ascii")
    return stream[256:304].decode("ascii")

# ------------------------------------------------------------------
# 81. Overlapping Export (cyclic left-rotated overlapping fragments)
# ------------------------------------------------------------------
def solve_overlapping_export(data, text=""):
    N = 101
    buf = {}
    for start, rot, frag in data["records"]:
        # Undo cyclic left rotation by rot -> rotate right by rot
        r = rot % len(frag)
        orig = frag[-r:] + frag[:-r] if r else frag
        for i, v in enumerate(orig):
            pos = (start + i) % N
            if pos in buf:
                assert buf[pos] == v, f"Overlap mismatch at {pos}: {buf[pos]} vs {v}"
            buf[pos] = v
    ans = ",".join(str(buf[idx]) for idx in data["indices"])
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 83. Causal Order (poset + linear positional moments via CP-SAT)
# ------------------------------------------------------------------
def solve_causal_order(data, text=""):
    import zlib as _zlib
    events = data["events"]
    n = len(events)
    model = cp_model.CpModel()
    pos = {ev: model.NewIntVar(0, n - 1, ev) for ev in events}
    model.AddAllDifferent(list(pos.values()))
    for a, b in data["precedence"]:
        model.Add(pos[a] < pos[b])
    for grp in data["groups"]:
        ms = sorted(grp["members"])
        model.Add(sum(pos[m] for m in ms) == grp["slot_sum"])
        model.Add(sum((i + 1) * pos[m] for i, m in enumerate(ms)) == grp["weighted"])

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    for _ in range(20):
        st = solver.Solve(model)
        assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), "Causal Order failed"
        order = sorted(events, key=lambda e: int(solver.Value(pos[e])))
        ans = ",".join(order)
        if (_zlib.crc32(ans.encode("ascii")) & 0xFFFFFFFF) == data["order_crc32"]:
            return ans
        # Block this solution
        diffs = []
        for e in events:
            val = int(solver.Value(pos[e]))
            b = model.NewBoolVar(f"blk_{e}_{len(model.Proto().constraints)}")
            model.Add(pos[e] != val).OnlyEnforceIf(b)
            model.Add(pos[e] == val).OnlyEnforceIf(b.Not())
            diffs.append(b)
        model.AddBoolOr(diffs)
    raise RuntimeError("Causal Order CRC mismatch")

# ------------------------------------------------------------------
# 84. Subset Transcript (34-bit MITM subset sum with count + cubes)
# ------------------------------------------------------------------
def solve_subset_transcript(data, text=""):
    ws = data["weights"]
    t_sum = data["sum"]
    t_chk = data["check"]
    n = len(ws)
    target_k = 15
    m = re.search(r"exactly\s+(\d+)\s+set bits", text, re.I)
    if m:
        target_k = int(m.group(1))
    cubes = [(i + 1) ** 3 for i in range(n)]
    half = n // 2

    # Build left dict: (cnt, w_sum) -> list of (cube_sum, mask)
    left = {}
    for mask in range(1 << half):
        cnt = mask.bit_count()
        if cnt > target_k:
            continue
        s = 0
        c = 0
        mm = mask
        while mm:
            lb = mm & -mm
            idx = lb.bit_length() - 1
            s += ws[idx]
            c += cubes[idx]
            mm ^= lb
        if s <= t_sum and c <= t_chk:
            key = (cnt, s, c)
            left[key] = mask

    rn = n - half
    for mask in range(1 << rn):
        cnt = mask.bit_count()
        need_k = target_k - cnt
        if need_k < 0 or need_k > half:
            continue
        s = 0
        c = 0
        mm = mask
        while mm:
            lb = mm & -mm
            idx = half + lb.bit_length() - 1
            s += ws[idx]
            c += cubes[idx]
            mm ^= lb
        need = (need_k, t_sum - s, t_chk - c)
        if need in left:
            full = left[need] | (mask << half)
            idxs = [i for i in range(n) if (full >> i) & 1]
            ans = ",".join(str(i) for i in idxs)
            if "answer_sha256" not in data or hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]:
                return ans
    raise RuntimeError("Subset Transcript failed")


# ------------------------------------------------------------------
# 82. Exponent Ledger (odd exponents mod 65537)
# ------------------------------------------------------------------
def solve_exponent_ledger(data, text=""):
    p = data["p"]
    phi = p - 1
    cal = data["calibration"]
    dlogs = {}
    # Precompute odd powers of each calibration base
    tables = {}
    exps = []
    for base, val in cal:
        if base not in tables:
            tbl = {}
            b2 = (base * base) % p
            cur = base % p
            for e in range(1, phi, 2):
                tbl[cur] = e
                cur = (cur * b2) % p
            tables[base] = tbl
        exps.append(tables[base][val % p])
    invs = [pow(e, -1, phi) for e in exps]
    chars = [pow(t, invs[j % len(invs)], p) for j, t in enumerate(data["target"])]
    ans = bytes(chars).decode("ascii")
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 83. Causal Order (poset + linear positional moments via CP-SAT)
# ------------------------------------------------------------------
def solve_causal_order(data, text=""):
    import zlib as _zlib
    events = data["events"]
    n = len(events)
    model = cp_model.CpModel()
    pos = {ev: model.NewIntVar(0, n - 1, ev) for ev in events}
    model.AddAllDifferent(list(pos.values()))
    for a, b in data["precedence"]:
        model.Add(pos[a] < pos[b])
    for grp in data["groups"]:
        ms = sorted(grp["members"])
        model.Add(sum(pos[m] for m in ms) == grp["slot_sum"])
        model.Add(sum((i + 1) * pos[m] for i, m in enumerate(ms)) == grp["weighted"])

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    for _ in range(20):
        st = solver.Solve(model)
        assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), "Causal Order failed"
        order = sorted(events, key=lambda e: int(solver.Value(pos[e])))
        ans = ",".join(order)
        if (_zlib.crc32(ans.encode("ascii")) & 0xFFFFFFFF) == data["order_crc32"]:
            return ans
        # Block this solution
        diffs = []
        for e in events:
            val = int(solver.Value(pos[e]))
            b = model.NewBoolVar(f"blk_{e}_{len(model.Proto().constraints)}")
            model.Add(pos[e] != val).OnlyEnforceIf(b)
            model.Add(pos[e] == val).OnlyEnforceIf(b.Not())
            diffs.append(b)
        model.AddBoolOr(diffs)
    raise RuntimeError("Causal Order CRC mismatch")

# ------------------------------------------------------------------
# 84. Subset Transcript (34-bit MITM subset sum with count + cubes)
# ------------------------------------------------------------------
def solve_subset_transcript(data, text=""):
    ws = data["weights"]
    t_sum = data["sum"]
    t_chk = data["check"]
    n = len(ws)
    target_k = 15
    m = re.search(r"exactly\s+(\d+)\s+set bits", text, re.I)
    if m:
        target_k = int(m.group(1))
    cubes = [(i + 1) ** 3 for i in range(n)]
    half = n // 2

    # Build left dict: (cnt, w_sum) -> list of (cube_sum, mask)
    left = {}
    for mask in range(1 << half):
        cnt = mask.bit_count()
        if cnt > target_k:
            continue
        s = 0
        c = 0
        mm = mask
        while mm:
            lb = mm & -mm
            idx = lb.bit_length() - 1
            s += ws[idx]
            c += cubes[idx]
            mm ^= lb
        if s <= t_sum and c <= t_chk:
            key = (cnt, s, c)
            left[key] = mask

    rn = n - half
    for mask in range(1 << rn):
        cnt = mask.bit_count()
        need_k = target_k - cnt
        if need_k < 0 or need_k > half:
            continue
        s = 0
        c = 0
        mm = mask
        while mm:
            lb = mm & -mm
            idx = half + lb.bit_length() - 1
            s += ws[idx]
            c += cubes[idx]
            mm ^= lb
        need = (need_k, t_sum - s, t_chk - c)
        if need in left:
            full = left[need] | (mask << half)
            idxs = [i for i in range(n) if (full >> i) & 1]
            ans = ",".join(str(i) for i in idxs)
            if "answer_sha256" not in data or hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]:
                return ans
    raise RuntimeError("Subset Transcript failed")



