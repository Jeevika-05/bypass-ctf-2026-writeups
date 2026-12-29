import os, struct
import numpy as np
from PIL import Image

OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"
VIS = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\vis"
os.makedirs(VIS, exist_ok=True)

with open(r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png", "rb") as f:
    raw = f.read()
pos = 8
delays = []
while pos + 8 <= len(raw):
    ln, ct = struct.unpack(">I4s", raw[pos:pos+8])
    cd = raw[pos+8:pos+8+ln]
    pos += 12 + ln
    if ct == b"fcTL":
        delays.append(struct.unpack(">IIIIIHHBB", cd)[5])

base = np.load(os.path.join(OUT, "frame_000.npy"))

# Group 1
b1 = base[300:300+176, 64:64+576]
print("=== GROUP 1 ===")
g1 = []
for i in range(1, 9):
    arr = np.load(os.path.join(OUT, f"frame_{i:03d}.npy"))
    d = arr.astype(np.int16) - b1.astype(np.int16)
    g1.append((delays[i], i, d))

g1.sort()
for delay, i, d in g1:
    r, b = d[:,:,0], d[:,:,2]
    eq = np.array_equal(r, b)
    neg = np.array_equal(r, -b)
    # Check tile size
    print(f"d={delay} F{i:03d}: R==B? {eq}  R==-B? {neg}  sum={d.sum()}  R_mean={r.mean():.4f}  nz_R={np.count_nonzero(r)}/{r.size}")

# Check tile/block uniformity in Group 1
r0 = g1[0][2][:,:,0]
for bs in [2, 4, 8, 11, 16]:
    h, w = r0.shape
    if h % bs == 0 and w % bs == 0:
        blocks = r0.reshape(h//bs, bs, w//bs, bs)
        uniform = np.all(blocks == blocks[:, :1, :, :1])
        print(f"  G1 F{g1[0][1]} R uniform in {bs}x{bs} blocks? {uniform}")

# Check per-pixel distribution across the 8 frames (sum, mean, std, unique values)
g1_r = np.stack([x[2][:,:,0] for x in g1], axis=0) # (8, 176, 576)
g1_r_sum = g1_r.sum(axis=0)
print(f"G1 R sum across 8 frames: min={g1_r_sum.min()} max={g1_r_sum.max()} uniq={np.unique(g1_r_sum)[:30]} (#={len(np.unique(g1_r_sum))})")
# Save visualizations of each frame diff R and the sum
for k, (delay, i, d) in enumerate(g1):
    r = d[:,:,0]
    img = ((r + 8) * 255 // 16).astype(np.uint8)
    Image.fromarray(img).save(os.path.join(VIS, f"g1_d{delay}_F{i:03d}.png"))

img_sum = ((g1_r_sum - g1_r_sum.min()) * 255 // max(1, (g1_r_sum.max() - g1_r_sum.min()))).astype(np.uint8)
Image.fromarray(img_sum).save(os.path.join(VIS, "g1_sum.png"))
# Save abs sum and nonzero count
g1_nz = np.count_nonzero(g1_r, axis=0)
print(f"G1 nonzero count per pixel: uniq={np.unique(g1_nz)}")
Image.fromarray((g1_nz * 255 // 8).astype(np.uint8)).save(os.path.join(VIS, "g1_nz.png"))

# Also check if diff values in G1 are constant per 4x4 or 8x8 block or just rows/cols
for rsize in [1, 2, 4, 8, 16]:
    if 176 % rsize == 0:
        for csize in [1, 2, 4, 8, 16]:
            if 576 % csize == 0 and (rsize > 1 or csize > 1):
                blocks = r0.reshape(176//rsize, rsize, 576//csize, csize)
                if np.all(blocks == blocks[:, :1, :, :1]):
                    print(f"  G1 R0 uniform in {rsize}x{csize}!")

# Check if diff_R == +- 2 * frame_something or check base clipping
r_clip = (b1[:,:,0] < 8) | (b1[:,:,0] > 247) | (b1[:,:,2] < 8) | (b1[:,:,2] > 247)
print(f"G1 base near 0/255: {np.count_nonzero(r_clip)} pixels")
# Check where R != -B
r0, b0 = g1[0][2][:,:,0], g1[0][2][:,:,2]
diff_rb = r0 + b0
print(f"G1 F{g1[0][1]} (R+B) uniq: {np.unique(diff_rb)}  (R-B) uniq: {np.unique(r0-b0)}")
print("Sample nonzero pixel diffs (R, B, base_R, base_B):")
ys, xs = np.where(r0 != 0)
for y, x in list(zip(ys, xs))[:10]:
    print(f"  ({y},{x}): dR={r0[y,x]} dB={b0[y,x]} baseR={b1[y,x,0]} baseB={b1[y,x,2]}")

# Group 2
b2 = base[128:128+264, 64:64+72]
print("\n=== GROUP 2 ===")
by_delay = {}
for idx in range(9, 129):
    arr = np.load(os.path.join(OUT, f"frame_{idx:03d}.npy"))
    d = arr.astype(np.int16) - b2.astype(np.int16)
    by_delay.setdefault(delays[idx], []).append((idx, d))

for del_val in [1, 2, 8]:
    tri = by_delay[del_val]
    for copy_i, (idx, d) in enumerate(tri):
        r, b = d[:,:,0], d[:,:,2]
        print(f"d={del_val} copy={copy_i} F{idx:03d}: R==B? {np.array_equal(r,b)} R==-B? {np.array_equal(r,-b)} uniq_R={np.unique(r)} counts_R={[(v, int((r==v).sum())) for v in np.unique(r)]}")
    # Check block uniformity
    r0 = tri[0][1][:,:,0]
    for bs in [2, 3, 4, 6, 8, 12, 24]:
        if 264 % bs == 0 and 72 % bs == 0:
            blocks = r0.reshape(264//bs, bs, 72//bs, bs)
            if np.all(blocks == blocks[:, :1, :, :1]):
                print(f"  G2 d={del_val} copy=0 uniform in {bs}x{bs}!")
    # Check sum of 3 copies
    s3 = tri[0][1][:,:,0] + tri[1][1][:,:,0] + tri[2][1][:,:,0]
    print(f"  G2 d={del_val} sum3 uniq={np.unique(s3)} counts={[(int(v), int((s3==v).sum())) for v in np.unique(s3)]}")
    # Check majority vote / sign of sum3
    Image.fromarray((((s3 + 9) * 255) // 18).astype(np.uint8)).save(os.path.join(VIS, f"g2_d{del_val}_sum3.png"))
    Image.fromarray((((r0 + 3) * 255) // 6).astype(np.uint8)).save(os.path.join(VIS, f"g2_d{del_val}_c0.png"))

# Check base clipping in G2
print(f"G2 base min/max R: {b2[:,:,0].min()}/{b2[:,:,0].max()} B: {b2[:,:,2].min()}/{b2[:,:,2].max()}")
# Check how many pixels have R != -B across all G2
ne_cnt = 0
for del_val, tri in by_delay.items():
    for idx, d in tri:
        if not np.array_equal(d[:,:,0], -d[:,:,2]):
            ne_cnt += 1
print(f"G2 frames with R != -B: {ne_cnt}")
eq_cnt = 0
for del_val, tri in by_delay.items():
    for idx, d in tri:
        if not np.array_equal(d[:,:,0], d[:,:,2]):
            eq_cnt += 1
print(f"G2 frames with R != B: {eq_cnt}")
