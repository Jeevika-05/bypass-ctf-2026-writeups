import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
from itertools import product

BASE = Path(__file__).resolve().parent
img = Image.open(BASE / "work/Sable_Waypoint.png").convert("RGB")
arr = np.array(img)

hits = {
    0: [(72, 58, 'rot0'), (44, 72, 'rot0'), (44, 2, 'rot0')],          # A
    1: [(58, 58, 'rot270_flip'), (44, 30, 'rot270_flip'), (16, 16, 'rot270_flip')], # B
    2: [(72, 72, 'rot0'), (30, 16, 'rot0'), (2, 58, 'rot0')],          # C
    3: [(72, 30, 'rot90_flip'), (58, 2, 'rot90_flip'), (30, 2, 'rot90_flip')], # D
    4: [(72, 2, 'rot0_flip'), (16, 30, 'rot0_flip'), (2, 16, 'rot0_flip')], # E
    5: [(16, 72, 'rot0_flip'), (16, 2, 'rot0_flip'), (2, 44, 'rot0_flip')], # F
}

range2 = [[0,5,5233],[2,4,1764],[1,5,980],[1,4,196],[3,4,3332],[0,4,6664],[1,3,1960],[2,5,196],[0,1,4900],[1,2,1960],[4,5,784],[2,3,6272],[3,5,4900],[0,2,4900],[0,3,3332]]

solutions = []
for combo in product(*[hits[i] for i in range(6)]):
    mismatches = []
    for a, b, d2 in range2:
        ra, ca, _ = combo[a]
        rb, cb, _ = combo[b]
        act = (ra - rb)**2 + (ca - cb)**2
        if act != d2:
            mismatches.append((a, b, act, d2))
    if len(mismatches) <= 1:
        solutions.append((combo, mismatches))

print(f"Found {len(solutions)} solution(s) with <= 1 mismatch:")
for combo, mm in solutions:
    for i, (r, c, o) in enumerate(combo):
        print(f"  Plate {chr(65+i)}: atlas (row={r:2d}, col={c:2d}) orient={o}")
    print(f"  Mismatches: {[(chr(65+a)+'-'+chr(65+b), act, d2) for a,b,act,d2 in mm]}")

# Save enlarged zoomed-in strips of each real plate in the atlas with its matching numbered cells!
# Wait: also detect which cells in each PLATE (original) have numbers 01..16 (dark pixels in cell center)
ax0, ay0, acell, asize = 35, 90, 10, 96
plates_cfg = [[1020,112,25,11],[1308,112,25,11],[1596,112,25,11],[1020,438,25,11],[1308,438,25,11],[1596,438,25,11]]

# Detect numbered cells in each original plate (they have dark/black text pixels inside)
# First check what color text is in plates
def dihedral_coords(r, c, sz, oname):
    # Matches numpy rot90(g, k) and optional fliplr
    # Create index grid to be 100% bug-free!
    idx = np.arange(sz * sz).reshape(sz, sz)
    k = int(oname.split('_')[0][3:]) // 90
    g = np.rot90(idx, k)
    if oname.endswith('_flip'):
        g = np.fliplr(g)
    pos = np.argwhere(g == r * sz + c)[0]
    return int(pos[0]), int(pos[1])

# Make a composite image showing for each plate A..F: the numbered cells side by side!
# For each plate, crop every cell that has a label in the original plate (save both original plate cell and mapped atlas cell)
if len(solutions) == 1:
    combo = solutions[0][0]
    for pi, (x0, y0, cell, sz) in enumerate(plates_cfg):
        ar0, ac0, oname = combo[pi]
        # Find labeled cells in original plate (check pixel std or dark pixel count inside inner 19x19)
        labeled = []
        for r in range(sz):
            for c in range(sz):
                patch = arr[y0+r*cell+3:y0+(r+1)*cell-3, x0+c*cell+3:x0+(c+1)*cell-3]
                if np.min(patch) < 100: # dark glyph
                    labeled.append((r, c))
        print(f"Plate {chr(65+pi)}: {len(labeled)} labeled cells -> {labeled}")
        # Build strip: top row = original plate cell (25x25 scaled 2x -> 50x50), bottom row = atlas cell (10x10 scaled 5x -> 50x50)
        strip = Image.new("RGB", (max(1, len(labeled)) * 54, 112), (240, 240, 240))
        for i, (r, c) in enumerate(labeled):
            orig_crop = img.crop((x0+c*cell, y0+r*cell, x0+(c+1)*cell, y0+(r+1)*cell)).resize((50, 50), Image.NEAREST)
            ar, ac = dihedral_coords(r, c, sz, oname)
            atlas_crop = img.crop((ax0+(ac0+ac)*acell, ay0+(ar0+ar)*acell, ax0+(ac0+ac+1)*acell, ay0+(ar0+ar+1)*acell)).resize((50, 50), Image.NEAREST)
            strip.paste(orig_crop, (i*54 + 2, 2))
            strip.paste(atlas_crop, (i*54 + 2, 58))
        outp = BASE / "work" / f"plate_{chr(65+pi)}_chars.png"
        strip.save(outp)
    print("Saved plate_*_chars.png strips to work/")
