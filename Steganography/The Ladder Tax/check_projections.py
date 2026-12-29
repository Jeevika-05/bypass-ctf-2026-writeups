import os, struct, zlib, itertools, json
import numpy as np
from collections import Counter

PATH = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png"
OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"
P = 43

with open(PATH, "rb") as f:
    raw = f.read()

pos = 8
cur_fctl = None
cur_idat = bytearray()
frame_idats = []
while pos + 8 <= len(raw):
    ln, ct = struct.unpack(">I4s", raw[pos:pos+8])
    cd = raw[pos+8:pos+8+ln]
    pos += 12 + ln
    if ct == b"fcTL":
        if cur_fctl is not None:
            frame_idats.append((cur_fctl, bytes(cur_idat)))
            cur_idat = bytearray()
        cur_fctl = struct.unpack(">IIIIIHHBB", cd)
    elif ct == b"IDAT":
        cur_idat.extend(cd)
    elif ct == b"fdAT":
        cur_idat.extend(cd[4:])
    elif ct == b"IEND":
        if cur_fctl is not None:
            frame_idats.append((cur_fctl, bytes(cur_idat)))
        break

def get_filters(idx):
    fctl, idat = frame_idats[idx]
    return list(zlib.decompress(idat)[::fctl[1]*3+1])

g1_sorted_idx = sorted(range(1, 9), key=lambda i: frame_idats[i][0][5])
digits = get_filters(0)
for idx in g1_sorted_idx:
    digits.extend(get_filters(idx))

def from_b5(ds):
    v = 0
    for d in ds:
        v = v * 5 + d
    return v

anchor_count = from_b5(digits[:4])
anchors = []
for k in range(anchor_count):
    enc = from_b5(digits[4 + 8*k : 4 + 8*(k+1)])
    val = enc & 63
    y, x = divmod(enc >> 6, P)
    anchors.append((y, x, val))

# Decode Group 2
base = np.load(os.path.join(OUT, "frame_000.npy"))
b2 = base[128:128+264, 64:64+72]

def decode_bits(arr):
    d = (arr.astype(np.int16) - b2.astype(np.int16))[:, :, 0]
    bits = (d[::6, ::6] > 0).astype(int)
    a = int("".join(str(x) for x in bits[0, :6]), 2)
    b = int("".join(str(x) for x in bits[0, 6:]), 2)
    rows = [int("".join(str(x) for x in bits[1+j]), 2) for j in range(P)]
    bins = [0] * P
    for j in range(P):
        bins[(a * j + b) % P] = rows[j]
    return a, b, bins

by_label = {}
for idx in range(9, 129):
    lbl = frame_idats[idx][0][5]
    arr = np.load(os.path.join(OUT, f"frame_{idx:03d}.npy"))
    by_label.setdefault(lbl, []).append(decode_bits(arr))

TOTAL = 58551
MU = TOTAL / (P * P)
print(f"TOTAL={TOTAL}, MU={MU:.4f}")

# Check anchor consistency for known slopes 0..6 and Y-sums (label 44)
proj_known = {}
candidates = {}
for lbl in sorted(by_label):
    copies = [c[2] for c in by_label[lbl]]
    hdrs = [(c[0], c[1]) for c in by_label[lbl]]
    base_bins = [None] * P
    amb = []
    for v in range(P):
        vals = [copies[0][v], copies[1][v], copies[2][v]]
        cnt = Counter(vals).most_common()
        if cnt[0][1] >= 2:
            base_bins[v] = cnt[0][0]
        else:
            amb.append((v, vals))
    if not amb:
        proj_known[lbl] = base_bins
    else:
        rem = TOTAL - sum(x for x in base_bins if x is not None)
        v0, c0 = amb[0]
        v1, c1 = amb[1]
        sols = []
        for x0 in c0:
            for x1 in c1:
                if x0 + x1 == rem:
                    cand = list(base_bins)
                    cand[v0] = x0
                    cand[v1] = x1
                    sols.append(cand)
        candidates[lbl] = (sols, amb, hdrs)

print(f"Resolved 0-amb labels: {sorted(proj_known)}")
sol_counts = Counter(len(v[0]) for v in candidates.values())
print(f"Unanchored labels ({len(candidates)}) solution counts (sum=={TOTAL}): {sorted(sol_counts.items())}")

# Print any label with >1 solution
for lbl, (sols, amb, hdrs) in sorted(candidates.items()):
    if len(sols) != 1:
        print(f"  lbl {lbl}: {len(sols)} sols! amb={amb}")

# Verify known slopes 0..6 and y-sums (44) against anchors!
def anchor_stats(s):
    # returns count[v], sum[v] for v=0..42
    cnt = np.zeros(P, dtype=np.int64)
    sm = np.zeros(P, dtype=np.int64)
    for y, x, val in anchors:
        v = y if s is None else (x + s * y) % P
        cnt[v] += 1
        sm[v] += val
    return cnt, sm

def check_bounds(vec, s):
    cnt, sm = anchor_stats(s)
    vec = np.array(vec, dtype=np.int64)
    lo = sm
    hi = sm + 63 * (P - cnt)
    return bool(np.all((vec >= lo) & (vec <= hi)))

print("\nSanity check known projections vs anchors:")
for lbl in [1, 2, 3, 4, 5, 6, 7, 44]:
    s = None if lbl == 44 else lbl - 1
    vec = np.array(proj_known[lbl], dtype=np.float64)
    cnt, sm = anchor_stats(s)
    ok = check_bounds(vec, s)
    # expected contribution of anchors above mean
    a_exc = sm - MU * cnt
    p_exc = vec - TOTAL / P
    corr = np.corrcoef(a_exc, p_exc)[0, 1]
    # Also compute mean residual per unanchored cell variance
    res = (vec - sm) - MU * (P - cnt)
    # moments (mod P? or ordinary?)
    m1 = sum(v * int(vec[v]) for v in range(P))
    m2 = sum(v*v * int(vec[v]) for v in range(P))
    m3 = sum(v*v*v * int(vec[v]) for v in range(P))
    print(f"  lbl={lbl:2d} s={str(s):4s}: bounds_ok={ok} corr={corr:+.4f} res_std={res.std():.1f} | m1%43={m1%P:2d} m2%43={m2%P:2d} m3%43={m3%P:2d} | min={int(vec.min())} max={int(vec.max())}")

# Also check correlation matrix of the 32 unanchored labels vs slopes 7..42!
un_lbls = sorted(candidates)
un_vecs = np.array([candidates[l][0][0] for l in un_lbls], dtype=np.float64)
# Check moments for unanchored too!
print("\nUnanchored label counts for unique moments & checking if bounds rule out slopes:")
avail_slopes = list(range(7, P))
A_exc = np.zeros((len(avail_slopes), P), dtype=np.float64)
for si, s in enumerate(avail_slopes):
    cnt, sm = anchor_stats(s)
    A_exc[si] = sm - MU * cnt

# Compute correlation AND residual squared norm!
score = np.zeros((len(un_lbls), len(avail_slopes)), dtype=np.float64)
for li, lbl in enumerate(un_lbls):
    vec = un_vecs[li]
    p_exc = vec - TOTAL / P
    for si, s in enumerate(avail_slopes):
        if not check_bounds(vec, s):
            score[li, si] = -1e9
        else:
            score[li, si] = np.corrcoef(A_exc[si], p_exc)[0, 1]

# Also check how strong the diagonal/max is for each label!
print("Top-3 slope correlations for first 10 unanchored labels:")
for li in range(min(10, len(un_lbls))):
    order = np.argsort(-score[li])[:3]
    top = [(avail_slopes[si], round(float(score[li, si]), 3)) for si in order]
    print(f"  lbl {un_lbls[li]:2d}: {top}")

# Check anchor-matrix uniqueness of slope 0..6 (compare true slope corr vs wrong slope corr)
print("\nCompare true vs best-wrong correlation for known slopes 0..6:")
for lbl in range(1, 8):
    true_s = lbl - 1
    vec = np.array(proj_known[lbl], dtype=np.float64)
    p_exc = vec - TOTAL / P
    corrs = []
    for s in range(P):
        cnt, sm = anchor_stats(s)
        a_exc = sm - MU * cnt
        corrs.append((np.corrcoef(a_exc, p_exc)[0, 1], s))
    corrs.sort(reverse=True)
    rank = [s for _, s in corrs].index(true_s) + 1
    print(f"  lbl {lbl} (true s={true_s}): rank={rank}/43, corr={corrs[rank-1][0]:+.4f}, top3={[(s, round(c,3)) for c,s in corrs[:3]]}")

# Save parsed data to JSON for next scripts
save = {
    "anchors": anchors,
    "total": TOTAL,
    "known": {str(k): v for k, v in proj_known.items()},
    "unanchored": {str(l): candidates[l][0] for l in un_lbls},
}
with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\parsed.json", "w") as f:
    json.dump(save, f)
print("\nSaved work/parsed.json")

# Check DFT of known projections to see if M is smooth or structured or random!
f_known = np.fft.rfft(np.array(proj_known[1], dtype=np.float64))
print("Know s=0 DFT magnitudes (k=1..10):", np.round(np.abs(f_known[1:11]), 1))
print("Known s=0 values (first 15):", proj_known[1][:15])
print("Known s=0 std:", np.std(proj_known[1]))
print("Random uniform [0,63] sum of 43 std:", np.sqrt(43 * (64**2 - 1) / 12))
