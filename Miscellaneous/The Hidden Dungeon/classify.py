"""Map image -> grid of biome ids (one cell = 16 px = 4x4 blocks), shading-aware.
usage: python classify.py <map.png> <template.txt> <preview.png>
Template: one line per row, biome ids separated by spaces, -1 = unknown.
Grid origin is pixel (1,10); the dungeon icon (image centre) is then 94.75 blocks east, 55 south."""
import sys
from PIL import Image

X0, Y0 = 1, 10
BIOMES = {  # id: (name, cubiomes/Chunkbase colour)
    1: ("plains", 0x8db360), 4: ("forest", 0x056621), 132: ("flower_forest", 0x2d8e49),
    27: ("birch_forest", 0x307444), 29: ("dark_forest", 0x40511a), 185: ("cherry_grove", 0xff91c8),
    177: ("meadow", 0x60a445), 16: ("beach", 0xfade55), 7: ("river", 0x0000ff),
    34: ("windswept_forest", 0x5b7352), 32: ("old_growth_pine_taiga", 0x596651),
    129: ("sunflower_plains", 0xb5db88), 5: ("taiga", 0x0b6a5f), 3: ("windswept_hills", 0x606060),
}


def fit(px, base):
    """residual of px against base darkened (k*base) or lightened (mix with white)."""
    k = max(0.0, min(1.0, sum(a * b for a, b in zip(px, base)) / sum(b * b for b in base)))
    d = sum((a - k * b) ** 2 for a, b in zip(px, base))
    w = [255 - b for b in base]
    t = sum((a - b) * c for a, b, c in zip(px, base, w)) / max(1, sum(c * c for c in w))
    t = max(0.0, min(0.8, t))
    l = sum((a - b - t * c) ** 2 for a, b, c in zip(px, base, w))
    shade = (k - 1) if d < l else t
    return min(d, l) ** 0.5 + 25 * abs(shade)


im = Image.open(sys.argv[1]).convert("RGB")
W, H = im.size
cols, rows = (W - X0) // 16, (H - Y0) // 16
grid, prev = [], Image.new("RGB", (cols * 16, rows * 16))
for r in range(rows):
    line = []
    for c in range(cols):
        x, y = X0 + 16 * c + 8, Y0 + 16 * r + 8
        px = im.getpixel((x, y))
        best = -1
        if not (abs(x - W // 2) < 20 and abs(y - H // 2) < 20) and max(px) >= 55:
            best = min(BIOMES, key=lambda i: fit(px, [(BIOMES[i][1] >> s) & 255 for s in (16, 8, 0)]))
        line.append(best)
        col = (0, 0, 0) if best < 0 else tuple((BIOMES[best][1] >> s) & 255 for s in (16, 8, 0))
        prev.paste(col, (16 * c, 16 * r, 16 * c + 16, 16 * r + 16))
    grid.append(line)
open(sys.argv[2], "w", newline="\n").write("\n".join(" ".join(map(str, l)) for l in grid) + "\n")
prev.save(sys.argv[3])
from collections import Counter
print(cols, rows, {BIOMES.get(k, ("?",))[0]: v for k, v in Counter(v for l in grid for v in l).items()})
