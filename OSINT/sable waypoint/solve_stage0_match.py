import numpy as np
from PIL import Image
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parent
img = Image.open(BASE / "work/Sable_Waypoint.png").convert("RGB")
arr = np.array(img)

ax0, ay0, acell, asize = 35, 90, 10, 96
# Inspect pixel colors of cell (0,0) in atlas
print("Atlas cell (0,0) corner pixels:")
cell0 = arr[ay0:ay0+acell, ax0:ax0+acell]
vals = Counter(tuple(int(x) for x in p) for p in cell0.reshape(-1, 3))
print("  top colors:", vals.most_common(6))
print("  (0,0):", tuple(int(x) for x in cell0[0,0]), "(1,1):", tuple(int(x) for x in cell0[1,1]), "(2,2):", tuple(int(x) for x in cell0[2,2]))

# Compute dominant (mode) color for each atlas cell
palette = [
    (171, 165, 190),
    (158, 190, 200),
    (218, 201, 160),
    (155, 188, 167),
    (180, 202, 172),
    (189, 199, 220),
    (218, 175, 155),
]
pal_to_idx = {c: i for i, c in enumerate(palette)}
# Wait: earlier atlas (1,1) had only 7 unique colors! Let's check if (0,0) or (0,9) or mode gives exact 7 colors
atlas_idx = np.full((asize, asize), -1, dtype=int)
for r in range(asize):
    for c in range(asize):
        patch = arr[ay0+r*acell:ay0+(r+1)*acell, ax0+c*acell:ax0+(c+1)*acell].reshape(-1, 3)
        cnt = Counter(tuple(int(x) for x in p) for p in patch)
        for col, _ in cnt.most_common():
            if col in pal_to_idx:
                atlas_idx[r, c] = pal_to_idx[col]
                break

print("Atlas unmatched cells:", np.sum(atlas_idx == -1))

plates_cfg = [[1020,112,25,11],[1308,112,25,11],[1596,112,25,11],[1020,438,25,11],[1308,438,25,11],[1596,438,25,11]]
plates_idx = []
for pi, (x0, y0, cell, sz) in enumerate(plates_cfg):
    pidx = np.full((sz, sz), -1, dtype=int)
    for r in range(sz):
        for c in range(sz):
            patch = arr[y0+r*cell:y0+(r+1)*cell, x0+c*cell:x0+(c+1)*cell].reshape(-1, 3)
            cnt = Counter(tuple(int(x) for x in p) for p in patch)
            for col, _ in cnt.most_common():
                if col in pal_to_idx:
                    pidx[r, c] = pal_to_idx[col]
                    break
    plates_idx.append(pidx)
    print(f"Plate {chr(65+pi)} unmatched cells: {np.sum(pidx == -1)}")

# Also check if (1,1) differs from mode in atlas
atlas_11 = np.array([[pal_to_idx.get(tuple(int(x) for x in arr[ay0+r*acell+1, ax0+c*acell+1]), -1) for c in range(asize)] for r in range(asize)])
print("Atlas mode == (1,1):", np.sum(atlas_idx == atlas_11), "/", asize*asize)

def dihedral(g):
    out = []
    for k in range(4):
        rot = np.rot90(g, k)
        out.append((f"rot{90*k}", rot))
        out.append((f"rot{90*k}_flip", np.fliplr(rot)))
    return out

# Check best match score (fraction of matching cells) for each plate
print("\nBest matches (allowing partial match, and checking exact):")
for pi, pc in enumerate(plates_idx):
    name = chr(65 + pi)
    sz = pc.shape[0]
    best = (0, None)
    exact = []
    for oname, p in dihedral(pc):
        for r in range(asize - sz + 1):
            for c in range(asize - sz + 1):
                score = int(np.sum(atlas_idx[r:r+sz, c:c+sz] == p))
                if score == sz * sz:
                    exact.append((r, c, oname))
                if score > best[0]:
                    best = (score, (r, c, oname))
    print(f"Plate {name}: exact={exact}, best={best[0]}/{sz*sz} at {best[1]}")

# Wait: what about plate_idx[r,c] == atlas_idx[r,c] with a single-pixel-shifted or color-mapped or non-unit step?
# Check if Plate A (top-left) matches anywhere with a step or check border!
print("\nPlate A grid (color indices 0..6):")
print(plates_idx[0])
