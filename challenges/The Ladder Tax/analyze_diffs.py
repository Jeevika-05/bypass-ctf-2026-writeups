import os
import numpy as np
from PIL import Image

OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"
base = np.load(os.path.join(OUT, "frame_000.npy"))

# Group 1: frames 1..8 at (64, 300), size 576x176
b1 = base[300:300+176, 64:64+576]
print("=== GROUP 1 (frames 1..8, 576x176 @(64,300)) ===")
g1_delays = [202, 204, 207, 201, 206, 205, 208, 203]
g1_frames = []
for i in range(1, 9):
    arr = np.load(os.path.join(OUT, f"frame_{i:03d}.npy"))
    diff = arr.astype(np.int16) - b1.astype(np.int16)
    xor = np.bitwise_xor(arr, b1)
    nz = np.count_nonzero(diff)
    print(f"F{i:03d} (d={g1_delays[i-1]}): diff min={diff.min()} max={diff.max()} unique_diffs={np.unique(diff)[:20]} (#={len(np.unique(diff))}) xor_max={xor.max()} nz={nz}")
    g1_frames.append((g1_delays[i-1], i, arr, diff, xor))

# Check if diffs are small LSB/bit modifications or tile swaps
for d, i, arr, diff, xor in sorted(g1_frames):
    print(f"  sorted d={d} F{i:03d}: diff_R={np.unique(diff[:,:,0])[:10]} diff_G={np.unique(diff[:,:,1])[:10]} diff_B={np.unique(diff[:,:,2])[:10]}")

# Check XOR of all 8 or diffs between frames
g1_sorted = sorted(g1_frames)
print("\nPairwise XOR min/max between F1 and F2:")
x12 = np.bitwise_xor(g1_sorted[0][2], g1_sorted[1][2])
print(f"  x12 unique count={len(np.unique(x12))} min={x12.min()} max={x12.max()}")

# Check if frame diff is purely in LSBs or specific values
print("\nCheck diff abs sum per channel for each G1 frame:")
for d, i, arr, diff, xor in g1_sorted:
    print(f"  d={d} F{i:03d}: nz_R={np.count_nonzero(diff[:,:,0])} nz_G={np.count_nonzero(diff[:,:,1])} nz_B={np.count_nonzero(diff[:,:,2])} | xor_unique_R={np.unique(xor[:,:,0])[:10]}")

# Group 2: frames 9..128 at (64, 128), size 72x264
b2 = base[128:128+264, 64:64+72]
print("\n=== GROUP 2 (frames 9..128, 72x264 @(64,128)) ===")
g2_info = []
import struct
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

by_delay = {}
for idx in range(9, 129):
    d = delays[idx]
    arr = np.load(os.path.join(OUT, f"frame_{idx:03d}.npy"))
    diff = arr.astype(np.int16) - b2.astype(np.int16)
    xor = np.bitwise_xor(arr, b2)
    by_delay.setdefault(d, []).append((idx, arr, diff, xor))
    if idx < 15:
        print(f"F{idx:03d} (d={d:2d}): diff min={diff.min()} max={diff.max()} uniq={np.unique(diff)[:15]} (#={len(np.unique(diff))}) nz={np.count_nonzero(diff)} xor_uniq={np.unique(xor)[:15]}")

# Compare the 3 frames sharing the same delay!
print("\nCompare 3 frames sharing delay=1 and delay=2:")
for d in [1, 2, 8]:
    tri = by_delay[d]
    print(f"Delay {d}: indices={[t[0] for t in tri]}")
    for a in range(3):
        idx, arr, diff, xor = tri[a]
        print(f"  copy {a} (F{idx:03d}): diff_uniq={np.unique(diff)} xor_uniq={np.unique(xor)} nz_RGB={[np.count_nonzero(diff[:,:,c]) for c in range(3)]}")
    x01 = np.bitwise_xor(tri[0][1], tri[1][1])
    x02 = np.bitwise_xor(tri[0][1], tri[2][1])
    x12 = np.bitwise_xor(tri[1][1], tri[2][1])
    x012 = np.bitwise_xor(x01, tri[2][1])
    print(f"  xor(0,1) uniq={np.unique(x01)[:10]} nz={np.count_nonzero(x01)}")
    print(f"  xor(0,2) uniq={np.unique(x02)[:10]} nz={np.count_nonzero(x02)}")
    print(f"  xor(1,2) uniq={np.unique(x12)[:10]} nz={np.count_nonzero(x12)}")
    print(f"  xor(0,1,2) vs b2: nz={np.count_nonzero(x012 - b2)} min={(x012.astype(np.int16)-b2.astype(np.int16)).min()} max={(x012.astype(np.int16)-b2.astype(np.int16)).max()}")
