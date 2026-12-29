"""Contact sheet of selected frames: python contact.py out.png f1 f2 ..."""
import sys, os
import numpy as np
from PIL import Image
import frames
F, _ = frames.load()
out, idx = sys.argv[1], [int(x) for x in sys.argv[2:]]
cols = 3
tiles = [Image.fromarray(F[i]) for i in idx]
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("L", (480 * cols, 270 * rows), 0)
for k, t in enumerate(tiles):
    sheet.paste(t, ((k % cols) * 480, (k // cols) * 270))
sheet.save(out)
