import os, struct
import numpy as np
from PIL import Image

OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"
VIS = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\vis"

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

# GROUP 1: 8 frames, 2x2 blocks -> (8, 88, 288)
b1 = base[300:300+176, 64:64+576]
g1_list = []
for i in range(1, 9):
    arr = np.load(os.path.join(OUT, f"frame_{i:03d}.npy"))
    d = (arr.astype(np.int16) - b1.astype(np.int16))[:, :, 0]
    g1_list.append((delays[i], i, d[::2, ::2]))
g1_list.sort()
g1_stack = np.stack([x[2] for x in g1_list], axis=0) # (8, 88, 288)
print("G1 stack shape:", g1_stack.shape)

# Check linear combinations of the 8 frames (in sorted delay order 201..208)
# Notice frames 0..4 have mean +0.65, frames 5..7 have mean -0.64!
w_signs = np.array([1, 1, 1, 1, 1, -1, -1, -1])
comb = np.tensordot(w_signs, g1_stack, axes=([0], [0]))
print("G1 signed combo (+++++---) min/max:", comb.min(), comb.max(), "uniq:", np.unique(comb))
Image.fromarray(((comb - comb.min()) * 255 // max(1, comb.max()-comb.min())).astype(np.uint8)).save(os.path.join(VIS, "g1_combo_signed.png"))

# Also check simple sum / 4, and save binary masks for each nonzero count
nz = np.count_nonzero(g1_stack, axis=0)
for c in [1, 4, 8]:
    ys, xs = np.where(nz == c)
    print(f"G1 nz=={c}: count={len(ys)} ({len(ys)/(88*288)*100:.2f}%)")
    Image.fromarray(((nz == c).astype(np.uint8)) * 255).save(os.path.join(VIS, f"g1_nz_{c}.png"))
    # Print a few sample 8-vectors
    vecs = g1_stack[:, ys[:5], xs[:5]].T
    print(f"  sample 8-vecs (d=201..208): {vecs.tolist()}")

# Print unique values of |v| at each nz count
for c in [1, 4, 8]:
    ys, xs = np.where(nz == c)
    vecs = g1_stack[:, ys, xs].T
    print(f"G1 nz=={c}: unique vals={np.unique(vecs)} sum_uniq={np.unique(vecs.sum(axis=1))} signed_sum_uniq={np.unique((vecs*w_signs).sum(axis=1))}")
    # Check unique |v| patterns
    if c == 8:
        print(f"  distinct row vectors count: {len(np.unique(vecs, axis=0))}")
        vals, cnts = np.unique(vecs, axis=0, return_counts=True)
        for v, cnt in zip(vals[:12], cnts[:12]):
            print(f"    {v.tolist()} x{cnt}")
    elif c == 4:
        print(f"  distinct row vectors count: {len(np.unique(vecs, axis=0))}")
        # check which frames are nonzero
        mask = (vecs != 0).astype(int)
        mvals, mcnts = np.unique(mask, axis=0, return_counts=True)
        for m, cnt in zip(mvals[:12], mcnts[:12]):
            print(f"    mask {m.tolist()} x{cnt}")
    elif c == 1:
        print(f"  distinct row vectors count: {len(np.unique(vecs, axis=0))}")
        vals, cnts = np.unique(vecs, axis=0, return_counts=True)
        for v, cnt in zip(vals[:16], cnts[:16]):
            print(f"    {v.tolist()} x{cnt}")

# Check autocorrelation / periodicity of G1 along 88x288
print("\nG1 nz==1..8 unique row counts:")
print("  min/max y where nz==8:", np.where(nz==8)[0].min(), np.where(nz==8)[0].max())
print("  min/max y where nz==4:", np.where(nz==4)[0].min(), np.where(nz==4)[0].max())
print("  min/max y where nz==1:", np.where(nz==1)[0].min(), np.where(nz==1)[0].max())

# Check G1 frame correlation matrix (8x8)
flat = g1_stack.reshape(8, -1).astype(np.float64)
gram = (flat @ flat.T) / flat.shape[1]
print("\nG1 Gram matrix (divided by N):")
print(np.round(gram, 2))
# Also check Hadamard orthogonality on nz==8!
ys, xs = np.where(nz == 8)
if len(ys) > 0:
    f8 = g1_stack[:, ys, xs].astype(np.float64)
    print("\nG1 Gram on nz==8:")
    print(np.round((f8 @ f8.T) / f8.shape[1], 2))
