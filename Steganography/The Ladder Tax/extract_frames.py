import struct, zlib, os
import numpy as np
from PIL import Image

PATH = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png"
OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"
os.makedirs(OUT, exist_ok=True)

with open(PATH, "rb") as f:
    data = f.read()

pos = 8
ihdr = None
frames = []
cur_fctl = None
cur_idat = bytearray()

while pos + 8 <= len(data):
    length, ctype = struct.unpack(">I4s", data[pos:pos+8])
    cdata = data[pos+8:pos+8+length]
    pos += 12 + length
    if ctype == b"IHDR":
        ihdr = struct.unpack(">IIBBBBB", cdata)
        print("IHDR:", ihdr)
    elif ctype == b"acTL":
        num_frames, num_plays = struct.unpack(">II", cdata)
        print(f"acTL: num_frames={num_frames} num_plays={num_plays}")
    elif ctype == b"fcTL":
        if cur_fctl is not None:
            frames.append((cur_fctl, bytes(cur_idat)))
            cur_idat = bytearray()
        cur_fctl = struct.unpack(">IIIIIHHBB", cdata)
    elif ctype == b"IDAT":
        cur_idat.extend(cdata)
    elif ctype == b"fdAT":
        # first 4 bytes are sequence number
        cur_idat.extend(cdata[4:])
    elif ctype == b"IEND":
        if cur_fctl is not None:
            frames.append((cur_fctl, bytes(cur_idat)))
        break

print(f"Parsed {len(frames)} frames")

def decode_png_raw(w, h, bpp, raw_zlib):
    raw = zlib.decompress(raw_zlib)
    stride = w * bpp
    expected = h * (stride + 1)
    assert len(raw) == expected, f"len {len(raw)} != expected {expected}"
    out = np.zeros((h, w, bpp), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.uint8)
    idx = 0
    for y in range(h):
        ftype = raw[idx]
        idx += 1
        line = np.frombuffer(raw[idx:idx+stride], dtype=np.uint8).copy()
        idx += stride
        if ftype == 0:
            pass
        elif ftype == 1: # Sub
            for i in range(bpp, stride):
                line[i] = (int(line[i]) + int(line[i-bpp])) & 0xFF
        elif ftype == 2: # Up
            line = ((line.astype(np.int16) + prev.astype(np.int16)) & 0xFF).astype(np.uint8)
        elif ftype == 3: # Average
            for i in range(stride):
                a = int(line[i-bpp]) if i >= bpp else 0
                b = int(prev[i])
                line[i] = (int(line[i]) + ((a + b) >> 1)) & 0xFF
        elif ftype == 4: # Paeth
            for i in range(stride):
                a = int(line[i-bpp]) if i >= bpp else 0
                b = int(prev[i])
                c = int(prev[i-bpp]) if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (int(line[i]) + pr) & 0xFF
        else:
            raise ValueError(f"Unknown filter {ftype}")
        prev = line
        out[y] = line.reshape(w, bpp)
    return out

def paeth_fast(raw_zlib, w, h, bpp):
    # Use PIL to decode a single-frame PNG constructed from IHDR+IDAT
    import io
    ihdr_data = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr_data) + chunk(b"IDAT", raw_zlib) + chunk(b"IEND", b"")
    return np.array(Image.open(io.BytesIO(png)))

g1_delays = []
g2_delays = []
for i, (fctl, idat) in enumerate(frames):
    seq, w, h, x, y, dnum, dden, disp, blend = fctl
    arr = paeth_fast(idat, w, h, 3)
    np.save(os.path.join(OUT, f"frame_{i:03d}.npy"), arr)
    if i <= 10 or i >= 125:
        print(f"F{i:03d}: seq={seq:3d} {w:3d}x{h:3d} @({x:3d},{y:3d}) delay={dnum:3d}/{dden} disp={disp} blend={blend} mean={arr.mean():.1f} std={arr.std():.1f} min={arr.min()} max={arr.max()}")
    if 1 <= i <= 8:
        g1_delays.append(dnum)
        Image.fromarray(arr).save(os.path.join(OUT, f"g1_{i:02d}_d{dnum}.png"))
    elif i >= 9:
        g2_delays.append(dnum)

Image.fromarray(paeth_fast(frames[0][1], 960, 960, 3)).save(os.path.join(OUT, "base_000.png"))

print("\nGroup 1 (frames 1..8) delays:", g1_delays)
print("Group 2 (frames 9..128) count:", len(g2_delays))
print("Group 2 delays:", g2_delays)
print("Group 2 min/max:", min(g2_delays), max(g2_delays))
print("Group 2 unique:", sorted(set(g2_delays)))
from collections import Counter
print("Group 2 counts:", sorted(Counter(g2_delays).items()))
