import json
import numpy as np

P = 43
with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\parsed.json") as f:
    data = json.load(f)

anchors = data["anchors"]
TOTAL = data["total"]
known = {int(k): np.array(v, dtype=np.int64) for k, v in data["known"].items()}
unanchored = {int(k): np.array(v[0], dtype=np.int64) for k, v in data["unanchored"].items()}

assignment = [
    (8, 31), (9, 20), (10, 19), (11, 18), (12, 7), (13, 16), (14, 21), (15, 22),
    (16, 42), (18, 24), (19, 34), (20, 15), (22, 23), (23, 33), (24, 10), (25, 40),
    (26, 41), (27, 38), (28, 29), (29, 35), (30, 37), (31, 27), (33, 28), (34, 30),
    (35, 8), (36, 39), (38, 14), (39, 32), (40, 13), (41, 11), (42, 12), (43, 26),
]
missing = [9, 17, 25, 36]

projs = {}
for s in range(7):
    projs[s] = known[s + 1]
for lbl, s in assignment:
    projs[s] = unanchored[lbl]
p_inf = known[44]

# Build linear system for the 4 missing projections u[0..3][0..42] (172 unknowns)
# Equations:
#  (1) For each anchor (y, x, val):
#      sum_{mi=0..3} u[mi][(x + missing[mi]*y) % P] = P*val + TOTAL - p_inf[y] - sum_{s in known} projs[s][(x + s*y) % P]
#  (2) For each missing slope mi=0..3:
#      sum_{v=0..42} u[mi][v] = TOTAL
N = len(anchors)
A = np.zeros((N + 4, 4 * P), dtype=np.float64)
b = np.zeros(N + 4, dtype=np.float64)

for k, (y, x, val) in enumerate(anchors):
    rhs = P * val + TOTAL - p_inf[y]
    for s, vec in projs.items():
        rhs -= vec[(x + s * y) % P]
    b[k] = rhs
    for mi, s in enumerate(missing):
        A[k, mi * P + (x + s * y) % P] = 1.0

for mi in range(4):
    A[N + mi, mi * P : (mi + 1) * P] = 1.0
    b[N + mi] = TOTAL

u_sol, _, rank, svals = np.linalg.lstsq(A, b, rcond=None)
res = A @ u_sol - b
print(f"Linear system: shape={A.shape}, rank={rank}/172, max_res={np.max(np.abs(res)):.2e}, min_sval={svals[-1]:.4f}")

# Round and verify exactness!
u_int = np.rint(u_sol).astype(np.int64)
print(f"Max rounding error on u: {np.max(np.abs(u_sol - u_int)):.2e}")
for mi, s in enumerate(missing):
    vec = u_int[mi * P : (mi + 1) * P]
    projs[s] = vec
    m1 = sum(v * int(vec[v]) for v in range(P)) % P
    m2 = sum(v*v * int(vec[v]) for v in range(P)) % P
    m3 = sum(v*v*v * int(vec[v]) for v in range(P)) % P
    print(f"  Reconstructed slope s={s:2d}: sum={vec.sum()} min={vec.min()} max={vec.max()} moments_mod43=({m1},{m2},{m3})")

# Invert Radon transform to get M[y, x]
M = np.zeros((P, P), dtype=np.int64)
bad_div = 0
for y in range(P):
    for x in range(P):
        acc = int(p_inf[y]) - TOTAL
        for s in range(P):
            acc += int(projs[s][(x + s * y) % P])
        if acc % P != 0:
            bad_div += 1
        M[y, x] = acc // P

print(f"\nMatrix M reconstructed!")
print(f"  bad_div (not divisible by 43): {bad_div}")
print(f"  min={M.min()}, max={M.max()}, sum={M.sum()} (expected {TOTAL})")

# Check all anchors
bad_anc = sum(1 for y, x, val in anchors if M[y, x] != val)
print(f"  anchor mismatches: {bad_anc}/{len(anchors)}")

# Check all 44 projections
bad_proj = 0
for y in range(P):
    if M[y].sum() != p_inf[y]:
        bad_proj += 1
for s in range(P):
    for v in range(P):
        sm = sum(int(M[y, (v - s * y) % P]) for y in range(P))
        if sm != projs[s][v]:
            bad_proj += 1
print(f"  projection bin mismatches (out of 1892): {bad_proj}")

if bad_div == 0 and bad_anc == 0 and bad_proj == 0 and M.min() >= 0 and M.max() <= 63:
    print("PERFECT EXACT RECONSTRUCTION OF M[43][43]!!")
    np.save(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\M.npy", M)
    # Also save as JSON
    with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\M.json", "w") as f:
        json.dump(M.tolist(), f)
    print("Saved work/M.npy and work/M.json")
