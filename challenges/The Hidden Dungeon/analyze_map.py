"""Dump PNG chunks and find the cell grid of the map fragment."""
import struct, sys
from PIL import Image
from collections import Counter
p = sys.argv[1] if len(sys.argv) > 1 else "work/map.png"
d = open(p, "rb").read()
i = 8
while i < len(d):
    n = struct.unpack(">I", d[i:i+4])[0]
    print(d[i+4:i+8].decode("latin1"), n, d[i+8:i+8+min(n, 60)] if d[i+4:i+8] != b"IDAT" else "")
    i += 12 + n
im = Image.open(p).convert("RGBA"); W, H = im.size; px = im.load()
xs, ys = Counter(), Counter()
for y in range(H):
    for x in range(1, W):
        if px[x, y] != px[x-1, y]: xs[x] += 1
for x in range(W):
    for y in range(1, H):
        if px[x, y] != px[x, y-1]: ys[y] += 1
print("x edges", sorted(k for k, v in xs.items() if v > 3))
print("y edges", sorted(k for k, v in ys.items() if v > 3))
