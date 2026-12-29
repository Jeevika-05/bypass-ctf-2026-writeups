import numpy as np
from PIL import Image
from pathlib import Path
import math

BASE = Path(__file__).resolve().parent
img = Image.open(BASE / "work/Sable_Waypoint.png").convert("RGB")
arr = np.array(img)

ax0, ay0, acell, asize = 35, 90, 10, 96
atlas = np.zeros((asize, asize, 3), dtype=np.uint8)
for r in range(asize):
    for c in range(asize):
        atlas[r, c] = arr[ay0 + r*acell + 1, ax0 + c*acell + 1]

plates_cfg = [[1020,112,25,11],[1308,112,25,11],[1596,112,25,11],[1020,438,25,11],[1308,438,25,11],[1596,438,25,11]]
plates = []
for pi, (x0, y0, cell, sz) in enumerate(plates_cfg):
    pc = np.zeros((sz, sz, 3), dtype=np.uint8)
    for r in range(sz):
        for c in range(sz):
            pc[r, c] = arr[y0 + r*cell + 2, x0 + c*cell + 2]
    plates.append(pc)

# Search each plate in atlas under all 8 dihedral symmetries
def dihedral(g):
    out = []
    for k in range(4):
        rot = np.rot90(g, k)
        out.append((f"rot{90*k}", rot))
        out.append((f"rot{90*k}_flip", np.fliplr(rot)))
    return out

matches = {}
for pi, pc in enumerate(plates):
    name = chr(65 + pi)
    sz = pc.shape[0]
    found = []
    for oname, p in dihedral(pc):
        for r in range(asize - sz + 1):
            for c in range(asize - sz + 1):
                if np.array_equal(atlas[r:r+sz, c:c+sz], p):
                    found.append((r, c, oname))
    matches[pi] = found
    print(f"Plate {name}: {len(found)} exact matches -> {found}")

# Also solve range2 lattice embedding (skip missing edge (0,5))
range2 = [[0,5,5233],[2,4,1764],[1,5,980],[1,4,196],[3,4,3332],[0,4,6664],[1,3,1960],[2,5,196],[0,1,4900],[1,2,1960],[4,5,784],[2,3,6272],[3,5,4900],[0,2,4900],[0,3,3332]]
def sq_pairs(n):
    res = []
    m = int(math.isqrt(n))
    for dx in range(-m, m+1):
        rem = n - dx*dx
        if rem >= 0:
            dy = int(math.isqrt(rem))
            if dy*dy == rem:
                res.append((dx, dy))
                if dy != 0:
                    res.append((dx, -dy))
    return res

d = {(a,b): d2//196 for i,(a,b,d2) in enumerate(range2) if i != 0}
for (a,b), v in list(d.items()):
    d[(b,a)] = v
pos = {1: (0,0), 4: (1,0)}
def backtrack(idx):
    if idx == 6:
        print("\nLattice embedding (units of 14 cells):", {chr(65+k): v for k,v in sorted(pos.items())})
        dx, dy = pos[0][0] - pos[5][0], pos[0][1] - pos[5][1]
        print(f"True A-F d2 = {(dx*dx+dy*dy)*196} (bad = 5233)")
        return True
    if idx in pos:
        return backtrack(idx+1)
    for dx, dy in sq_pairs(d[(1, idx)]):
        x, y = pos[1][0] + dx, pos[1][1] + dy
        if all((x-kx)**2 + (y-ky)**2 == d[(k, idx)] for k,(kx,ky) in pos.items() if (k, idx) in d):
            pos[idx] = (x, y)
            if backtrack(idx+1):
                return True
            del pos[idx]
    return False
backtrack(0)

# Verify pairwise distances between matched plate top-left corners!
if all(len(matches[i]) == 1 for i in range(6)):
    print("\nPairwise squared distances of matched plate top-left corners:")
    for a, b, d2 in range2:
        ra, ca, _ = matches[a][0]
        rb, cb, _ = matches[b][0]
        actual = (ra - rb)**2 + (ca - cb)**2
        flag = "  <-- BAD!" if actual != d2 else ""
        print(f"  {chr(65+a)}-{chr(65+b)}: actual={actual:5d}, given={d2:5d}{flag}")
