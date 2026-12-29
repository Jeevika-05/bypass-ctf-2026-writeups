import json, math, random
import numpy as np

P = 43
with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\parsed.json") as f:
    data = json.load(f)

anchors = data["anchors"]
TOTAL = data["total"]
MU = TOTAL / (P * P)

known = {int(k): np.array(v, dtype=np.int64) for k, v in data["known"].items()}
unanchored = {int(k): np.array(v[0], dtype=np.int64) for k, v in data["unanchored"].items()}

# Check moments of all 32 unanchored projections mod 43!
bad_m = 0
for lbl, vec in sorted(unanchored.items()):
    m1 = sum(v * int(vec[v]) for v in range(P)) % P
    m2 = sum(v*v * int(vec[v]) for v in range(P)) % P
    m3 = sum(v*v*v * int(vec[v]) for v in range(P)) % P
    if (m1, m2, m3) != (0, 18, 15):
        print(f"MOMENT MISMATCH lbl={lbl}: {(m1, m2, m3)}")
        bad_m += 1
print(f"Unanchored labels with moments mod 43 != (0, 18, 15): {bad_m}/32")

# Build anchor coordinates and target value:
# Exact identity: 43 * M[y, x] + T - P_inf[y] - sum_{s=0..6} P_s[x+sy] = sum_{s in 7..42} P_s[x+sy]
ay = np.array([a[0] for a in anchors], dtype=np.int64)
ax = np.array([a[1] for a in anchors], dtype=np.int64)
av = np.array([a[2] for a in anchors], dtype=np.int64)
N = len(anchors) # 250

target = P * av + TOTAL - known[44][ay]
for s in range(7):
    target -= known[s + 1][(ax + s * ay) % P]
# target = sum_{s in 7..42} P_s[x+sy]
# So residual for a subset of 32 assigned slopes is sum of 4 missing projections!
# Subtract mean (4 * TOTAL / P) from target - sum_32 to center around 0.
# Even better: also note each cell M[y,x] is in P_s once, so subtracting (x+sy) mean is equivalent.
# Precompute C[li, si] = P_{lbls[li]}[(ax + slopes[si]*ay) % P] - TOTAL/P  shape (32, 36, 250)
un_lbls = sorted(unanchored)
slopes = list(range(7, P)) # 36 slopes
L = len(un_lbls) # 32
S = len(slopes)  # 36

# Verify true signal variance estimate!
# Centered target: target_c = target - 36 * TOTAL / P = sum_{s in 7..42} (P_s[x+sy] - TOTAL/P)
target_c = target.astype(np.float64) - S * (TOTAL / P)
print(f"target_c mean={target_c.mean():.2f}, std={target_c.std():.2f}")

# Check theoretical std of sum of 36 projections vs 4 missing projections!
mean_p_var = np.mean([np.var(unanchored[l] - TOTAL/P) for l in un_lbls])
print(f"mean projection bin variance={mean_p_var:.1f} (std={math.sqrt(mean_p_var):.1f})")
print(f"expected std of target_c (36 slopes)={math.sqrt(36*mean_p_var):.1f}")
print(f"expected std of residual (4 missing)={math.sqrt(4*mean_p_var):.1f}")

# Precompute centered contribution matrix
C = np.zeros((L, S, N), dtype=np.float64)
for li, lbl in enumerate(un_lbls):
    vec = unanchored[lbl].astype(np.float64) - (TOTAL / P)
    for si, s in enumerate(slopes):
        idx = (ax + s * ay) % P
        C[li, si] = vec[idx]

# Precompute dot products with target_c: single-label score!
# Note: minimizing ||target_c - sum_i C[i, assign[i]]||^2
# Wait: expand ||target_c - sum_i v_i||^2 = ||target_c||^2 - 2 sum_i <target_c, v_i> + sum_{i,j} <v_i, v_j>
# Wait! For DISTINCT slopes s != s', are <C[li, s], C[lj, s']> small? Yes, ~0!
# Better: let's optimize the EXACT squared L2 norm ||R||^2 directly!

def run_opt(seed=0, max_iters=50000):
    rng = random.Random(seed)
    # Random initial assignment of 32 labels to 32 distinct slopes out of 36
    perm = list(range(S))
    rng.shuffle(perm)
    assign = perm[:L]
    free = perm[L:]
    R = target_c.copy()
    for li in range(L):
        R -= C[li, assign[li]]
    cur_sse = float(np.dot(R, R))
    best_sse = cur_sse
    best_assign = assign[:]

    # Simulated annealing + greedy descent!
    # First phase: greedy steepest descent then SA restarts
    for it in range(max_iters):
        # 50% move a label to a free slope, 50% swap two labels' slopes
        if rng.random() < 0.5:
            li = rng.randrange(L)
            fi = rng.randrange(S - L)
            s_old = assign[li]
            s_new = free[fi]
            delta = C[li, s_old] - C[li, s_new] # R_new = R + delta
            new_sse = float(np.dot(R + delta, R + delta))
            temp = max(1e3, 1e6 * (0.9997 ** it))
            if new_sse < cur_sse or (it < 25000 and rng.random() < math.exp((cur_sse - new_sse) / temp)):
                R += delta
                assign[li] = s_new
                free[fi] = s_old
                cur_sse = new_sse
                if cur_sse < best_sse:
                    best_sse = cur_sse
                    best_assign = assign[:]
        else:
            l1, l2 = rng.sample(range(L), 2)
            s1, s2 = assign[l1], assign[l2]
            delta = (C[l1, s1] + C[l2, s2]) - (C[l1, s2] + C[l2, s1])
            new_sse = float(np.dot(R + delta, R + delta))
            temp = max(1e3, 1e6 * (0.9997 ** it))
            if new_sse < cur_sse or (it < 25000 and rng.random() < math.exp((cur_sse - new_sse) / temp)):
                R += delta
                assign[l1] = s2
                assign[l2] = s1
                cur_sse = new_sse
                if cur_sse < best_sse:
                    best_sse = cur_sse
                    best_assign = assign[:]
    return best_sse, best_assign

# Also test greedy exact best-move hill climb from best SA result
def local_polish(assign):
    used = set(assign)
    free = [s for s in range(S) if s not in used]
    R = target_c.copy()
    for li in range(L):
        R -= C[li, assign[li]]
    cur = float(np.dot(R, R))
    improved = True
    while improved:
        improved = False
        best_gain = 0.0
        best_move = None
        for li in range(L):
            s_old = assign[li]
            for fi, s_new in enumerate(free):
                delta = C[li, s_old] - C[li, s_new]
                ns = float(np.dot(R + delta, R + delta))
                if cur - ns > best_gain:
                    best_gain = cur - ns
                    best_move = ("move", li, fi, delta, ns)
        for l1 in range(L):
            s1 = assign[l1]
            for l2 in range(l1 + 1, L):
                s2 = assign[l2]
                delta = (C[l1, s1] + C[l2, s2]) - (C[l1, s2] + C[l2, s1])
                ns = float(np.dot(R + delta, R + delta))
                if cur - ns > best_gain:
                    best_gain = cur - ns
                    best_move = ("swap", l1, l2, delta, ns)
        if best_move is not None:
            improved = True
            if best_move[0] == "move":
                _, li, fi, delta, ns = best_move
                s_old = assign[li]
                assign[li] = free[fi]
                free[fi] = s_old
            else:
                _, l1, l2, delta, ns = best_move
                assign[l1], assign[l2] = assign[l2], assign[l1]
            R += delta
            cur = ns
    return cur, assign

# Test theoretical single-label dot-product ranking FIRST!
dots = np.einsum("lsn,n->ls", C, target_c) # (32, 36)
print("\nExact anchor-residual linear-term correlation (should be ~sqrt(1/36)=0.167, wait check!):")
print(f"  Wait: check known s=0..6 against full target (before subtracting s=0..6)!")
full_t = (P * av + TOTAL - known[44][ay]).astype(np.float64) - P * (TOTAL / P)
for s in range(7):
    v = (known[s+1][(ax + s*ay) % P].astype(np.float64) - TOTAL / P)
    c = np.corrcoef(v, full_t)[0, 1]
    print(f"  true s={s}: corr(P_s, 43*M-P_inf)={c:+.4f}  (theory 1/sqrt(43)={1/math.sqrt(43):.4f})")

# Wait! For any label L assigned to slope s, test whether the residual R has ZERO component
# on the orthogonal complement of the 4 missing slopes?
# First let's run 3 quick SA seeds and check residual std!
best_overall = (1e30, None)
for seed in range(5):
    sse, asgn = run_opt(seed=seed, max_iters=15000)
    sse, asgn = local_polish(asgn)
    rms = math.sqrt(sse / N)
    missing = [slopes[s] for s in range(S) if s not in set(asgn)]
    print(f"seed={seed}: rms={rms:.2f} (sse={sse:.0f}) missing={missing}")
    if sse < best_overall[0]:
        best_overall = (sse, asgn[:])

# Check how close best_overall's rms is to expected 4-missing rms!
best_sse, best_asgn = best_overall
missing = [slopes[s] for s in range(S) if s not in set(best_asgn)]
print(f"\nBest RMS = {math.sqrt(best_sse/N):.2f}, expected true 4-missing RMS ≈ {math.sqrt(4*mean_p_var):.1f}")
print("Missing slopes:", missing)
print("Assignment (lbl -> slope):", [(un_lbls[i], slopes[best_asgn[i]]) for i in range(L)])

# CHECK IF THE ASSIGNMENT IS **EXACT** by projecting R onto the nullspace of the 4 missing slopes!
R = target_c.copy()
for li in range(L):
    R -= C[li, best_asgn[li]]
# Build incidence matrix B: (250, 4*43) for the 4 missing slopes
B = np.zeros((N, 4 * P), dtype=np.float64)
for mi, s in enumerate(missing):
    idx = (ax + s * ay) % P
    for k in range(N):
        B[k, mi * P + idx[k]] = 1.0
# Least-squares fit!
sol, _, rank, _ = np.linalg.lstsq(B, R, rcond=None)
fit_res = R - B @ sol
print(f"\nEXACT nullspace check for missing={missing}: rank={rank}/{4*P}")
print(f"  fit residual RMS = {np.sqrt(np.mean(fit_res**2)):.6f}, max_abs = {np.max(np.abs(fit_res)):.6f}")
