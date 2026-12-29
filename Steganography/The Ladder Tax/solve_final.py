import json, hashlib, hmac, struct, random, time
import numpy as np
from sympy.polys.matrices import DomainMatrix
from sympy.polys.domains import ZZ

# 1. Re-run path reconstruction directly from work/M.npy (deterministic, 0.6s)
P = 43
M = np.load(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\M.npy")
with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\ldr.json") as f:
    ldr = json.load(f)

MAX_LR, MAX_LD, MAX_T, MOD_S = 4, 6, 22, 11
INF = np.uint64((1 << 62) - 1)
prim = np.zeros((P, P), dtype=np.uint64)
sec = np.zeros((P, P), dtype=np.uint64)
stamp = np.zeros((P, P), dtype=np.int64)
for r in range(P):
    for c in range(P):
        v = int(M[r, c])
        prim[r, c] = v % 16
        sec[r, c] = ((131 * r + 197 * c + 53 * v) ^ ((r + 1) * (c + 1))) % 997
        stamp[r, c] = (((r + 1) * (c + 1)) ^ v) % 11

SHAPE = (MAX_LR + 1, MAX_LD + 1, 2, MAX_T + 1, MOD_S)
dp_rows = np.full((4, P) + SHAPE, INF, dtype=np.uint64)
parent = np.zeros((P, P) + SHAPE, dtype=np.uint8)
ROLL_IDX = [np.roll(np.arange(MOD_S), k) for k in range(MOD_S)]

def add_cost(r, c, is_ladder):
    p = prim[r, c] + (np.uint64(4) if is_ladder else np.uint64(0))
    return (p << np.uint64(32)) | sec[r, c]

def update_step(dst_dp, dst_par, src_dp, cost_add, st_shift, move_dir, is_lr, is_ld, code_same, code_turn):
    lr_end = MAX_LR + 1 - is_lr
    ld_end = MAX_LD + 1 - is_ld
    src_same = src_dp[:lr_end, :ld_end, move_dir, :, :]
    if st_shift != 0:
        src_same = src_same[..., ROLL_IDX[st_shift % MOD_S]]
    cand_same = np.where(src_same < INF, src_same + cost_add, INF)
    dst_view = dst_dp[is_lr:, is_ld:, move_dir, :, :]
    par_view = dst_par[is_lr:, is_ld:, move_dir, :, :]
    better = cand_same < dst_view
    if np.any(better):
        dst_view[better] = cand_same[better]
        par_view[better] = code_same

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

first_moves = [(0, 1, 0, 0, 0, 1), (1, 0, 1, 0, 0, 3)]
if (M[0, 0] >> 4) & 1:
    first_moves.append((0, 3, 0, 1, 0, 5))
if (M[0, 0] >> 5) & 1:
    first_moves.append((3, 0, 1, 0, 1, 7))
first_map = {(r, c): (d, lr, ld, code) for r, c, d, lr, ld, code in first_moves}

for r in range(P):
    cur_buf = dp_rows[r % 4]
    cur_buf.fill(INF)
    for c in range(P):
        if r == 0 and c == 0:
            continue
        dst_dp, dst_par = cur_buf[c], parent[r, c]
        if (r, c) in first_map:
            d, lr, ld, code = first_map[(r, c)]
            dst_dp[lr, ld, d, 0, stamp[r, c]] = add_cost(r, c, lr or ld)
            dst_par[lr, ld, d, 0, stamp[r, c]] = code
        st = int(stamp[r, c])
        if c >= 1:
            update_step(dst_dp, dst_par, cur_buf[c - 1], add_cost(r, c, False), st, 0, 0, 0, 1, 2)
        if r >= 1:
            update_step(dst_dp, dst_par, dp_rows[(r - 1) % 4, c], add_cost(r, c, False), st, 1, 0, 0, 3, 4)
        if c >= 3 and ((M[r, c - 3] >> 4) & 1):
            update_step(dst_dp, dst_par, cur_buf[c - 3], add_cost(r, c, True), st, 0, 1, 0, 5, 6)
        if r >= 3 and ((M[r - 3, c] >> 5) & 1):
            update_step(dst_dp, dst_par, dp_rows[(r - 3) % 4, c], add_cost(r, c, True), st, 1, 0, 1, 7, 8)

vals = dp_rows[(P - 1) % 4, P - 1][MAX_LR, MAX_LD, :, MAX_T, 5]
best_d = int(np.argmin(vals))
r, c, lr, ld, d, t, st = P - 1, P - 1, MAX_LR, MAX_LD, best_d, MAX_T, 5
path = []
while not (r == 0 and c == 0):
    code = int(parent[r, c, lr, ld, d, t, st])
    is_lad = 1 if code in (5, 6, 7, 8) else 0
    path.append([r, c, is_lad])
    old_st = (st - int(stamp[r, c])) % MOD_S
    if code in (1, 2):
        prev_d = 0 if code == 1 else 1; c -= 1
    elif code in (3, 4):
        prev_d = 1 if code == 3 else 0; r -= 1
    elif code in (5, 6):
        prev_d = 0 if code == 5 else 1; c -= 3; lr -= 1
    else:
        prev_d = 1 if code == 7 else 0; r -= 3; ld -= 1
    if not (r == 0 and c == 0) and prev_d != d:
        t -= 1
    d, st = prev_d, old_st
path.append([0, 0, 0])
path.reverse()

def decrypt_envelope(material_bytes, sealed):
    key = hashlib.sha256(material_bytes).digest()
    ct = bytes.fromhex(sealed["ciphertext"])
    stream = bytearray()
    ctr = 0
    while len(stream) < len(ct):
        stream.extend(hmac.new(key, struct.pack(">I", ctr), hashlib.sha256).digest())
        ctr += 1
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    ok = hashlib.sha256(pt).hexdigest() == sealed["sha256"]
    return ok, pt

ok3, pt3 = decrypt_envelope(json.dumps(path, separators=(",", ":")).encode("ascii"), ldr["sealed"])
assert ok3
stage3 = json.loads(pt3.decode("utf-8"))
print("Stage 3 unlocked OK. Observed count:", len(stage3["observed"]))

# 2. Build HNP equations
MOD = (1 << 61) - 1
SHIFT = 37
STEP = 1 << SHIFT
HALF = 1 << (SHIFT - 1)
SCALE = 1 << (61 - SHIFT) # 2^24, wait: B = HALF = 2^36, MOD ~ 2^61, so MOD/B = 2^25
B = HALF
W_E = 1 << 25 # scale error coords by 2^25 so B*W_E = 2^61
W_Z = 1       # scale z_j by 1 so |z_j - MOD//2| <= 2^60
W_EMB = 1 << 61

obs = stage3["observed"]
N = len(obs) # 36
K = 6
T_mat = []
C_vec = []
for i in range(1, N + 1):
    cell = path[i]
    row = []
    for j in range(K):
        msg = json.dumps([i, cell, j], separators=(",", ":")).encode("ascii")
        h = hashlib.sha256(msg).digest()[:8]
        tij = 1 + (int.from_bytes(h, "big") % (MOD - 1))
        row.append(tij)
    T_mat.append(row)
    C_vec.append(obs[i - 1] * STEP + HALF)

def check_z(z):
    if any(not (0 <= zj < MOD) for zj in z):
        return 0, []
    bad = []
    for i in range(N):
        val = sum(T_mat[i][j] * z[j] for j in range(K)) % MOD
        if (val >> SHIFT) != obs[i]:
            bad.append(i)
    return N - len(bad), bad

# LLL solver on a subset of indices (size m)
# We search for short vector (e_0*W_E, ..., e_{m-1}*W_E, z_0*W_Z, ..., z_5*W_Z, W_EMB)
# Row i (0..m-1): MOD*W_E at col i
# Row m+j (0..5): T[idx[i]][j]*W_E at col i, W_Z at col m+j
# Row m+6: -C[idx[i]]*W_E at col i, W_EMB at col m+6
# Actually center z_j around MOD//2 to halve z norm:
#   let z_j = z_j' + H_MOD, then sum t_ij z_j - c_i = sum t_ij z_j' - (c_i - sum t_ij H_MOD)
H_MOD = MOD // 2

def try_subset(idxs):
    m = len(idxs)
    dim = m + K + 1
    rows = [[0] * dim for _ in range(dim)]
    for a, i in enumerate(idxs):
        rows[a][a] = MOD * W_E
    for j in range(K):
        for a, i in enumerate(idxs):
            rows[m + j][a] = T_mat[i][j] * W_E
        rows[m + j][m + j] = W_Z
    for a, i in enumerate(idxs):
        cc = (C_vec[i] - sum(T_mat[i][j] * H_MOD for j in range(K))) % MOD
        rows[m + K][a] = -cc * W_E
    rows[m + K][m + K] = W_EMB

    dm = DomainMatrix(rows, (dim, dim), ZZ)
    red = dm.lll().to_list()
    for row in red:
        emb = int(row[m + K])
        if abs(emb) == W_EMB:
            sgn = 1 if emb > 0 else -1
            z = [(sgn * int(row[m + j]) // W_Z + H_MOD) % MOD for j in range(K)]
            matches, bad = check_z(z)
            if matches >= 30:
                return z, matches, bad
        elif abs(emb) == 0:
            continue
    return None, 0, []

# First test deterministic subsets? Just random subsets of size m=22!
rng = random.Random(42)
m = 22
t_start = time.time()
found_z = None
for trial in range(1, 60):
    idxs = sorted(rng.sample(range(N), m))
    z, matches, bad = try_subset(idxs)
    if z is not None:
        print(f"Trial {trial}: FOUND z with {matches}/36 matches! outlier indices (0-based)={bad} ({time.time()-t_start:.2f}s)")
        print("z =", z)
        if matches == 34:
            found_z = z
            break
    elif trial % 5 == 0:
        print(f"Trial {trial}: no hit yet ({time.time()-t_start:.2f}s)")

if found_z is None:
    print("Failed to recover z!")
    raise SystemExit(1)

material4 = json.dumps(found_z, separators=(",", ":")).encode("ascii")
ok4, pt4 = decrypt_envelope(material4, stage3["sealed"])
print(f"\nFinal SHA256 match: {ok4}")
print(f"Plaintext bytes: {pt4!r}")
if ok4:
    print(f"FLAG: {pt4.decode('utf-8')}")
