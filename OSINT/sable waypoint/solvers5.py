import hashlib, json, math, re, random
import numpy as np
from ortools.sat.python import cp_model
from collections import Counter, defaultdict
from solvers import gf_rref

# ------------------------------------------------------------------
# 85. Congruence Matrix (robust linear congruences mod p -> CRT)
# ------------------------------------------------------------------
def solve_congruence_matrix(data, text=""):
    from sympy.ntheory.modular import crt
    tables = data["tables"]
    k = len(tables[0]["rows"][0]) - 1
    rng = random.Random(42)

    mods = []
    sols = [[] for _ in range(k)]
    for tbl in tables:
        p = tbl["p"]
        rows = tbl["rows"]
        need = len(rows) - 3
        best = None
        for _ in range(500):
            samp = rng.sample(rows, k)
            R, pivs = gf_rref(samp, p)
            if pivs != list(range(k)):
                continue
            vec = [R[r][-1] for r in range(k)]
            hits = sum(1 for row in rows if sum(row[i] * vec[i] for i in range(k)) % p == row[k] % p)
            if best is None or hits > best[0]:
                best = (hits, vec)
                if hits >= need:
                    break
        assert best is not None and best[0] >= need, f"Table mod {p} failed: {best}"
        mods.append(p)
        for i in range(k):
            sols[i].append(best[1][i])

    out = [str(int(crt(mods, sols[i])[0])) for i in range(k)]
    ans = ",".join(out)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 87. Archive of Echoes: Broken Directory (dual-rev block chain)
# ------------------------------------------------------------------
def solve_archive_of_echoes_broken_directory(files, text=""):
    import base64, struct, zlib as _zlib
    card = files["directory-card.json"]
    nblocks = card["blocks"]
    term_crc = card["terminal_crc32"]
    target_sha = card["archive_sha256"]

    def try_decode(raw, rev):
        if len(raw) < 8:
            return None
        if rev == "A":
            ptag, ordinal, plen, crc = struct.unpack("<BBHI", raw[:8])
        else:
            crc, ordinal, ptag, plen = struct.unpack(">IBBH", raw[:8])
        if plen != len(raw) - 8 or plen % 2 != 0 or ordinal >= 8:
            return None
        w = (ptag ^ (ordinal * 29)) & 0xFF
        pay = bytes(b ^ w for b in raw[8:])
        # Expand RLE
        deltas = bytearray()
        for i in range(0, len(pay), 2):
            a, b = pay[i], pay[i + 1]
            cnt, val = (a, b) if rev == "A" else (b, a)
            if cnt == 0:
                return None
            deltas.extend([val] * cnt)
        # Undo XOR-delta
        plain = bytearray()
        prev = 0
        for d in deltas:
            cur = d ^ prev
            plain.append(cur)
            prev = cur
        if (_zlib.crc32(plain) & 0xFFFFFFFF) != crc:
            return None
        return (ptag, ordinal, crc, bytes(plain))

    by_crc_ord = defaultdict(list)
    seen = set()
    for name, item in files.items():
        if not name.startswith("fragments/"):
            continue
        raw = base64.b64decode(item["base64"])
        for rev in ("A", "B"):
            res = try_decode(raw, rev)
            if res is not None:
                ptag, ordinal, crc, plain = res
                key = (ptag, ordinal, crc, plain)
                if key not in seen:
                    seen.add(key)
                    by_crc_ord[(crc & 0xFF, ordinal)].append(res)

    # Index specifically for backward walk from term_crc
    by_full_crc = defaultdict(list)
    for lst in by_crc_ord.values():
        for res in lst:
            by_full_crc[(res[2], res[1])].append(res)

    # Backward DFS from (term_crc, (nblocks - 1) % 8) down to pos 0 (ptag == 0, ord == 0)
    def dfs(pos, low_tag, full_crc=None):
        ord_exp = pos % 8
        if full_crc is not None:
            cands = by_full_crc.get((full_crc, ord_exp), [])
        else:
            cands = by_crc_ord.get((low_tag, ord_exp), [])
        for ptag, ordinal, crc, plain in cands:
            if pos == 0:
                if ptag == 0:
                    yield [plain]
            else:
                for rest in dfs(pos - 1, ptag):
                    rest.append(plain)
                    yield rest

    for chain in dfs(nblocks - 1, term_crc & 0xFF, full_crc=term_crc):
        full = b"".join(chain)
        if hashlib.sha256(full).hexdigest() == target_sha:
            return full.decode("ascii")
    raise RuntimeError("Archive of Echoes: no valid chain matched SHA-256")

# ------------------------------------------------------------------
# 88. Blackout Timetable (infer gate schedules + curfew network)
# ------------------------------------------------------------------
def solve_blackout_timetable(files, text=""):
    from solvers import solve_violet_transit_curfew_network
    ge = files["gate-experiments.json"]
    net = files["network.json"]
    p_lo, p_hi = ge["period_range"]

    sched = {}
    for g in ge["gates"]:
        gid = g["gate"]
        obs = g["observations"]
        best = (-1, None)
        for p in range(p_lo, p_hi + 1):
            for phase in range(p):
                for span in range(1, p):
                    hits = sum(1 for t, v in obs if (1 if (t - phase) % p < span else 0) == v)
                    if hits > best[0]:
                        best = (hits, (p, phase, span))
        sched[gid] = best[1]

    # Build augmented network with inline [period, phase, open_span]
    edges_aug = []
    for eid, u, v, toll, dur, eng, risk, col, gid in net["edges"]:
        p, phase, span = sched[gid]
        edges_aug.append([eid, u, v, toll, dur, eng, risk, col, p, phase, span])
    aug_net = dict(net)
    aug_net["edges"] = edges_aug
    route_ans = solve_violet_transit_curfew_network(aug_net, text)
    sched_str = ";".join(f"{gid}:{sched[gid][0]},{sched[gid][1]},{sched[gid][2]}" for gid in sorted(sched.keys()))
    return f"{sched_str}|{route_ans}"


# ------------------------------------------------------------------
# 86. Alias Notebooks (bipartite matching on exact 19/30 matches)
# ------------------------------------------------------------------
def solve_alias_notebooks(data, text=""):
    locs = data["locations"]
    aliases = data["aliases"]
    n = len(locs)
    m = len(locs[0][1])
    need = m - 11

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{i}_{j}") if sum(1 for a, b in zip(aliases[i][1], locs[j][1]) if a == b) == need else None for j in range(n)] for i in range(n)]
    for i in range(n):
        model.AddExactlyOne([v for v in x[i] if v is not None])
    for j in range(n):
        model.AddExactlyOne([x[i][j] for i in range(n) if x[i][j] is not None])

    solver = cp_model.CpSolver()
    st = solver.Solve(model)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), "Alias Notebooks matching failed"
    out = [locs[next(j for j in range(n) if x[i][j] is not None and solver.Value(x[i][j]) == 1)][0] for i in range(n)]
    ans = ",".join(out)
    if "answer_sha256" in data:
        assert hashlib.sha256(ans.encode()).hexdigest() == data["answer_sha256"]
    return ans

# ------------------------------------------------------------------
# 87. Archive of Echoes: Broken Directory (dual-rev block chain)
# ------------------------------------------------------------------
def solve_archive_of_echoes_broken_directory(files, text=""):
    import base64, struct, zlib as _zlib
    card = files["directory-card.json"]
    nblocks = card["blocks"]
    term_crc = card["terminal_crc32"]
    target_sha = card["archive_sha256"]

    def try_decode(raw, rev):
        if len(raw) < 8:
            return None
        if rev == "A":
            ptag, ordinal, plen, crc = struct.unpack("<BBHI", raw[:8])
        else:
            crc, ordinal, ptag, plen = struct.unpack(">IBBH", raw[:8])
        if plen != len(raw) - 8 or plen % 2 != 0 or ordinal >= 8:
            return None
        w = (ptag ^ (ordinal * 29)) & 0xFF
        pay = bytes(b ^ w for b in raw[8:])
        # Expand RLE
        deltas = bytearray()
        for i in range(0, len(pay), 2):
            a, b = pay[i], pay[i + 1]
            cnt, val = (a, b) if rev == "A" else (b, a)
            if cnt == 0:
                return None
            deltas.extend([val] * cnt)
        # Undo XOR-delta
        plain = bytearray()
        prev = 0
        for d in deltas:
            cur = d ^ prev
            plain.append(cur)
            prev = cur
        if (_zlib.crc32(plain) & 0xFFFFFFFF) != crc:
            return None
        return (ptag, ordinal, crc, bytes(plain))

    by_crc_ord = defaultdict(list)
    seen = set()
    for name, item in files.items():
        if not name.startswith("fragments/"):
            continue
        raw = base64.b64decode(item["base64"])
        for rev in ("A", "B"):
            res = try_decode(raw, rev)
            if res is not None:
                ptag, ordinal, crc, plain = res
                key = (ptag, ordinal, crc, plain)
                if key not in seen:
                    seen.add(key)
                    by_crc_ord[(crc & 0xFF, ordinal)].append(res)

    # Index specifically for backward walk from term_crc
    by_full_crc = defaultdict(list)
    for lst in by_crc_ord.values():
        for res in lst:
            by_full_crc[(res[2], res[1])].append(res)

    # Backward DFS from (term_crc, (nblocks - 1) % 8) down to pos 0 (ptag == 0, ord == 0)
    def dfs(pos, low_tag, full_crc=None):
        ord_exp = pos % 8
        if full_crc is not None:
            cands = by_full_crc.get((full_crc, ord_exp), [])
        else:
            cands = by_crc_ord.get((low_tag, ord_exp), [])
        for ptag, ordinal, crc, plain in cands:
            if pos == 0:
                if ptag == 0:
                    yield [plain]
            else:
                for rest in dfs(pos - 1, ptag):
                    rest.append(plain)
                    yield rest

    for chain in dfs(nblocks - 1, term_crc & 0xFF, full_crc=term_crc):
        full = b"".join(chain)
        if hashlib.sha256(full).hexdigest() == target_sha:
            return full.decode("ascii")
    raise RuntimeError("Archive of Echoes: no valid chain matched SHA-256")

# ------------------------------------------------------------------
# 88. Blackout Timetable (infer gate schedules + curfew network)
# ------------------------------------------------------------------
def solve_blackout_timetable(files, text=""):
    from solvers import solve_violet_transit_curfew_network
    ge = files["gate-experiments.json"]
    net = files["network.json"]
    p_lo, p_hi = ge["period_range"]

    sched = {}
    for g in ge["gates"]:
        gid = g["gate"]
        obs = g["observations"]
        best = (-1, None)
        for p in range(p_lo, p_hi + 1):
            for phase in range(p):
                for span in range(1, p):
                    hits = sum(1 for t, v in obs if (1 if (t - phase) % p < span else 0) == v)
                    if hits > best[0]:
                        best = (hits, (p, phase, span))
        sched[gid] = best[1]

    # Build augmented network with inline [period, phase, open_span]
    edges_aug = []
    for eid, u, v, toll, dur, eng, risk, col, gid in net["edges"]:
        p, phase, span = sched[gid]
        edges_aug.append([eid, u, v, toll, dur, eng, risk, col, p, phase, span])
    aug_net = dict(net)
    aug_net["edges"] = edges_aug
    route_ans = solve_violet_transit_curfew_network(aug_net, text)
    sched_str = ";".join(f"{gid}:{sched[gid][0]},{sched[gid][1]},{sched[gid][2]}" for gid in sorted(sched.keys()))
    return f"{sched_str}|{route_ans}"

