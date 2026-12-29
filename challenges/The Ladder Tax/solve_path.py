import json, hashlib, hmac, struct, time
import numpy as np

P = 43
M = np.load(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\M.npy")
with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\ldr.json") as f:
    ldr = json.load(f)

MAX_LR = 4
MAX_LD = 6
MAX_T = 22
MOD_S = 11
INF = np.uint64((1 << 62) - 1)

t0 = time.time()

# Precompute cell costs and stamps
prim = np.zeros((P, P), dtype=np.uint64)
sec = np.zeros((P, P), dtype=np.uint64)
stamp = np.zeros((P, P), dtype=np.int64)
for r in range(P):
    for c in range(P):
        v = int(M[r, c])
        prim[r, c] = v % 16
        sec[r, c] = ((131 * r + 197 * c + 53 * v) ^ ((r + 1) * (c + 1))) % 997
        stamp[r, c] = (((r + 1) * (c + 1)) ^ v) % 11

# Check secondary max possible sum: 84 * 996 < 84000 << 2^32!
# Pack (primary, secondary) into uint64: (primary << 32) | secondary
# Wait: dp shape per cell: (5, 7, 2, 23, 11)
# Optimize: keep only cells? No, (43, 43, 5, 7, 2, 23, 11) uint64 is ~260 MB, fine!
# Even better: keep dp rolling by r (need r-3..r), and store parent uint8 for ALL cells (32 MB)!
SHAPE = (MAX_LR + 1, MAX_LD + 1, 2, MAX_T + 1, MOD_S)
# For row r, dp_rows[r % 4][c] has SHAPE
dp_rows = np.full((4, P) + SHAPE, INF, dtype=np.uint64)
# parent code: 0=none, 1=(R1, from d=0), 2=(R1, from d=1), 3=(D1, from d=0), 4=(D1, from d=1),
#              5=(R3, from d=0), 6=(R3, from d=1), 7=(D3, from d=0), 8=(D3, from d=1)
parent = np.zeros((P, P) + SHAPE, dtype=np.uint8)

# Note: initial direction does not count!
# So from (0,0), first move sets direction WITHOUT incrementing turns.
# Handle (0,0) transitions explicitly, then general DP for all other cells!
def add_cost(r, c, is_ladder):
    p = prim[r, c] + (np.uint64(4) if is_ladder else np.uint64(0))
    return (p << np.uint64(32)) | sec[r, c]

# Precompute roll tables for stamp shifts
ROLL_IDX = [np.roll(np.arange(MOD_S), k) for k in range(MOD_S)]

def update_step(dst_dp, dst_par, src_dp, cost_add, st_shift, move_dir, is_lr, is_ld, code_same, code_turn):
    # src_dp slices based on lr/ld increment
    lr_end = MAX_LR + 1 - is_lr
    ld_end = MAX_LD + 1 - is_ld
    # dst lr slice: is_lr:, dst ld slice: is_ld:
    # From same direction (prev_d = move_dir), no turn change
    src_same = src_dp[:lr_end, :ld_end, move_dir, :, :]
    # Roll stamp forward: new_stamp = (old_stamp + st_shift) % 11 => dst[..., ns] = src[..., (ns - st_shift) % 11]
    if st_shift != 0:
        src_same = src_same[..., ROLL_IDX[st_shift % MOD_S]]
    cand_same = src_same + cost_add
    # Prevent INF overflow
    cand_same = np.where(src_same < INF, cand_same, INF)

    dst_view = dst_dp[is_lr:, is_ld:, move_dir, :, :]
    par_view = dst_par[is_lr:, is_ld:, move_dir, :, :]
    better = cand_same < dst_view
    if np.any(better):
        dst_view[better] = cand_same[better]
        par_view[better] = code_same

    # From opposite direction (prev_d = 1 - move_dir), turns + 1
    src_turn = src_dp[:lr_end, :ld_end, 1 - move_dir, :MAX_T, :]
    if st_shift != 0:
        src_turn = src_turn[..., ROLL_IDX[st_shift % MOD_S]]
    cand_turn = np.where(src_turn < INF, src_turn + cost_add, INF)

    dst_t = dst_dp[is_lr:, is_ld:, move_dir, 1:, :]
    par_t = dst_par[is_lr:, is_ld:, move_dir, 1:, :]
    better_t = cand_turn < dst_t
    if np.any(better_t):
        dst_t[better_t] = cand_turn[better_t]
        par_t[better_t] = code_turn

# Handle first moves from (0, 0) (no turn counted, starting stamp=0, cost=0)
first_moves = [(0, 1, 0, 0, 0, 1), (1, 0, 1, 0, 0, 3)]
if (M[0, 0] >> 4) & 1:
    first_moves.append((0, 3, 0, 1, 0, 5))
if (M[0, 0] >> 5) & 1:
    first_moves.append((3, 0, 1, 0, 1, 7))

# We'll seed (r, c) inside the loop directly when we reach them!
first_map = {(r, c): (d, lr, ld, code) for r, c, d, lr, ld, code in first_moves}

# Wait: make sure first_map seeds get set properly!
for r in range(P):
    cur_buf = dp_rows[r % 4]
    cur_buf.fill(INF)
    for c in range(P):
        if r == 0 and c == 0:
            continue
        dst_dp = cur_buf[c]
        dst_par = parent[r, c]
        if (r, c) in first_map:
            d, lr, ld, code = first_map[(r, c)]
            dst_dp[lr, ld, d, 0, stamp[r, c]] = add_cost(r, c, lr or ld)
            dst_par[lr, ld, d, 0, stamp[r, c]] = code
        st = int(stamp[r, c])
        # From (r, c-1) R1
        if c >= 1:
            update_step(dst_dp, dst_par, cur_buf[c - 1], add_cost(r, c, False), st, 0, 0, 0, 1, 2)
        # From (r-1, c) D1
        if r >= 1:
            update_step(dst_dp, dst_par, dp_rows[(r - 1) % 4, c], add_cost(r, c, False), st, 1, 0, 0, 3, 4)
        # From (r, c-3) R3 (if bit 4 of M[r, c-3] set)
        if c >= 3 and ((M[r, c - 3] >> 4) & 1):
            update_step(dst_dp, dst_par, cur_buf[c - 3], add_cost(r, c, True), st, 0, 1, 0, 5, 6)
        # From (r-3, c) D3 (if bit 5 of M[r-3, c] set)
        if r >= 3 and ((M[r - 3, c] >> 5) & 1):
            update_step(dst_dp, dst_par, dp_rows[(r - 3) % 4, c], add_cost(r, c, True), st, 1, 0, 1, 7, 8)
    if r % 10 == 0:
        print(f"row {r}/42 done ({time.time()-t0:.2f}s)")

# Wait! In update_step, dst_dp[is_lr:, is_ld:, move_dir, :, :] is modified in place,
# AND first_map entry has lr+ld <= 1, turns=0, so no conflict with later steps (since (0,0) has INF).
end_dp = dp_rows[(P - 1) % 4, P - 1]
vals = end_dp[MAX_LR, MAX_LD, :, MAX_T, 5]
print(f"\nFinish states (lr=4, ld=6, turns=22, stamp=5): d=0 -> {vals[0]}, d=1 -> {vals[1]}")
best_d = int(np.argmin(vals))
best_packed = int(vals[best_d])
if best_packed >= int(INF):
    print("NO VALID PATH FOUND!")
    raise SystemExit(1)

best_p = best_packed >> 32
best_s = best_packed & 0xFFFFFFFF
print(f"BEST: primary={best_p}, secondary={best_s}, end_dir={best_d} (elapsed {time.time()-t0:.2f}s)")

# Reconstruct path
r, c = P - 1, P - 1
lr, ld, d, t, st = MAX_LR, MAX_LD, best_d, MAX_T, 5
path = []
while not (r == 0 and c == 0):
    code = int(parent[r, c, lr, ld, d, t, st])
    assert code != 0, f"Zero parent at {(r, c, lr, ld, d, t, st)}"
    is_lad = 1 if code in (5, 6, 7, 8) else 0
    path.append([r, c, is_lad])
    old_st = (st - int(stamp[r, c])) % MOD_S
    if code in (1, 2): # R1
        prev_d = 0 if code == 1 else 1
        c -= 1
    elif code in (3, 4): # D1
        prev_d = 1 if code == 3 else 0
        r -= 1
    elif code in (5, 6): # R3
        prev_d = 0 if code == 5 else 1
        c -= 3
        lr -= 1
    elif code in (7, 8): # D3
        prev_d = 1 if code == 7 else 0
        r -= 3
        ld -= 1
    if not (r == 0 and c == 0) and prev_d != d:
        t -= 1
    d = prev_d
    st = old_st

path.append([0, 0, 0])
path.reverse()

print(f"Path length: {len(path)} nodes ({len(path)-1} moves)")
assert (lr, ld, t, st) == (0, 0, 0, 0), f"End backtrace mismatch: {(lr, ld, t, st)}"

# Independent verification of EVERY constraint!
lr_cnt = ld_cnt = turns_cnt = st_sum = p_sum = s_sum = 0
prev_dir = None
for i in range(1, len(path)):
    pr, pc, _ = path[i - 1]
    r, c, lad = path[i]
    dr, dc = r - pr, c - pc
    if (dr, dc) == (0, 1):
        assert lad == 0
        cur_dir = 0
    elif (dr, dc) == (1, 0):
        assert lad == 0
        cur_dir = 1
    elif (dr, dc) == (0, 3):
        assert lad == 1 and ((M[pr, pc] >> 4) & 1)
        cur_dir = 0
        lr_cnt += 1
    elif (dr, dc) == (3, 0):
        assert lad == 1 and ((M[pr, pc] >> 5) & 1)
        cur_dir = 1
        ld_cnt += 1
    else:
        raise AssertionError(f"Bad step {(dr, dc)}")
    if prev_dir is not None and cur_dir != prev_dir:
        turns_cnt += 1
    prev_dir = cur_dir
    v = int(M[r, c])
    st_sum += (((r + 1) * (c + 1)) ^ v) % 11
    p_sum += (v % 16) + (4 if lad else 0)
    s_sum += ((131 * r + 197 * c + 53 * v) ^ ((r + 1) * (c + 1))) % 997

print(f"VERIFIED: lr={lr_cnt}, ld={ld_cnt}, turns={turns_cnt}, stamp%11={st_sum%11}, primary={p_sum}, secondary={s_sum}")

# Decrypt sealed ciphertext!
material = json.dumps(path, separators=(",", ":")).encode("ascii")
key = hashlib.sha256(material).digest()
ct = bytes.fromhex(ldr["sealed"]["ciphertext"])
stream = bytearray()
ctr = 0
while len(stream) < len(ct):
    stream.extend(hmac.new(key, struct.pack(">I", ctr), hashlib.sha256).digest())
    ctr += 1
pt = bytes(a ^ b for a, b in zip(ct, stream))
pt_sha = hashlib.sha256(pt).hexdigest()
exp_sha = ldr["sealed"]["sha256"]
print(f"SHA256 match: {pt_sha == exp_sha} ({pt_sha})")
if pt_sha == exp_sha:
    print("\n=== DECRYPTED PLAINTEXT ===")
    print(pt.decode("utf-8"))
else:
    print("Head bytes:", pt[:80])
