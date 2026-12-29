import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parent
img = Image.open(BASE / "work/Sable_Waypoint.png").convert("RGB")
arr = np.array(img)

ax0, ay0, acell, asize = 35, 90, 10, 96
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

atlas_idx = np.array([[pal_to_idx[tuple(int(x) for x in arr[ay0+r*acell+1, ax0+c*acell+1])] for c in range(asize)] for r in range(asize)])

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

def dihedral(g):
    out = []
    for k in range(4):
        rot = np.rot90(g, k)
        out.append((f"rot{90*k}", rot))
        out.append((f"rot{90*k}_flip", np.fliplr(rot)))
    return out

# Check EVERY match with score >= 90 for each plate
for pi, pc in enumerate(plates_idx):
    name = chr(65 + pi)
    sz = pc.shape[0]
    hits = []
    for oname, p in dihedral(pc):
        for r in range(0, asize - sz + 1):
            for c in range(0, asize - sz + 1):
                sc = int(np.sum(atlas_idx[r:r+sz, c:c+sz] == p))
                if sc >= 90:
                    hits.append((sc, r, c, oname))
    hits.sort(reverse=True)
    print(f"Plate {name}: {len(hits)} hits >= 90 -> {hits[:10]}")

# Now map the relative embedding {'A': (-4, 3), 'B': (0, 0), 'C': (1, 3), 'D': (-3, -1), 'E': (1, 0), 'F': (1, 2)}
# onto the 96x96 atlas! Try all 8 dihedral orientations and shifts on the 14-cell grid (offset 2 mod 14 -> 2, 16, 30, 44, 58, 72, 86? Wait 86+11=97>96, so 2..72!)
rel = {'A': (-4, 3), 'B': (0, 0), 'C': (1, 3), 'D': (-3, -1), 'E': (1, 0), 'F': (1, 2)}
# Check all matches (r, c) against rel under 8 symmetries!
best_matches = {
    'A': (44, 2, 'rot0'),
    'B': (16, 16, 'rot270_flip'),
    'C': (2, 58, 'rot0'),
    'D': (30, 2, 'rot90_flip'),
    'E': (2, 16, 'rot0_flip'),
    'F': (2, 44, 'rot0_flip'),
}
print("\nCompare best_matches (r,c) divided by 14:")
for k, (r, c, o) in best_matches.items():
    print(f"  {k}: ({r}, {c}) -> grid ({(r-2)//14}, {(c-2)//14})  orient={o}")

# Wait! In our embedding, A,B,C,D,E,F spans 5x4 = 70x56.
# Let's check distance matrix of best_matches:
keys = list("ABCDEF")
print("\nDistance matrix (in grid units of 14) of BEST MATCHES vs RANGE2:")
range2 = [[0,5,5233],[2,4,1764],[1,5,980],[1,4,196],[3,4,3332],[0,4,6664],[1,3,1960],[2,5,196],[0,1,4900],[1,2,1960],[4,5,784],[2,3,6272],[3,5,4900],[0,2,4900],[0,3,3332]]
for a, b, d2 in range2:
    ra, ca, _ = best_matches[chr(65+a)]
    rb, cb, _ = best_matches[chr(65+b)]
    act = (ra-rb)**2 + (ca-cb)**2
    print(f"  {chr(65+a)}-{chr(65+b)}: act={act:5d} ({act/196:4.1f})  given={d2:5d} ({d2/196:4.1f})")

#WAIT: Check the 3 differing cells in each plate!
print("\nDiffering cells in each best match:")
for pi, pc in enumerate(plates_idx):
    name = chr(65+pi)
    r, c, oname = best_matches[name]
    for on2, p in dihedral(pc):
        if on2 == oname:
            diffs = np.argwhere(atlas_idx[r:r+11, c:c+11] != p)
            print(f"  Plate {name}: diffs={diffs.tolist()}")
            break
