"""Turn the map fragment into a grid of biome classes (one char per 16px cell = 4x4 blocks).
W = wooded badlands (tan), B = badlands (orange), R = water (blue), ? = too dark/unclear.
Grid origin is pixel (2,15); the spawner icon (image centre 230,380) is 57 blocks east and
about 91 blocks south of that origin."""
import sys
from PIL import Image

im = Image.open(sys.argv[1]).convert("RGB")
rows = []
for r in range(46):
    row = ""
    for c in range(28):
        x, y = 2 + 16 * c + 8, 15 + 16 * r + 8
        if c == 14 and r == 22:          # spawner icon cell
            row += "?"
            continue
        R, G, B = im.getpixel((x, y))
        if B > 80 and B > R + 40 and B > G + 40:
            row += "R"
        elif R > 130 and G < 0.55 * R:
            row += "B"
        elif R > 70 and R >= G >= B and G > 0.7 * R:
            row += "W"
        else:
            row += "?"
    rows.append(row)
open(sys.argv[2], "w", newline="\n").write("\n".join(rows) + "\n")
print("\n".join(rows))
