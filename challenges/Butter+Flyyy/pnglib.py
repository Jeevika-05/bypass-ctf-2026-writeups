"""Minimal PNG read/write for 8-bit RGB, non-interlaced (no Pillow needed)."""
import struct, zlib
import numpy as np

def read(path):
    d = open(path, "rb").read()
    pos, idat = 8, b""
    while pos + 8 <= len(d):
        l = struct.unpack(">I", d[pos:pos+4])[0]; t = d[pos+4:pos+8]; body = d[pos+8:pos+8+l]
        if t == b"IHDR": w, h = struct.unpack(">II", body[:8]); assert body[8:10] == b"\x08\x02" and body[12] == 0
        elif t == b"IDAT": idat += body
        pos += 12 + l
    raw = zlib.decompress(idat); n = w * 3
    out = np.zeros((h, n), np.uint8); prev = bytearray(n)
    for y in range(h):
        f = raw[y*(n+1)]; line = bytearray(raw[y*(n+1)+1:(y+1)*(n+1)])
        for i in range(n):
            a = line[i-3] if i >= 3 else 0; b = prev[i]; c = prev[i-3] if i >= 3 else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y] = np.frombuffer(bytes(line), np.uint8); prev = line
    return out.reshape(h, w, 3)

def write(path, arr):
    arr = np.ascontiguousarray(arr.astype(np.uint8))
    if arr.ndim == 2: arr = np.repeat(arr[..., None], 3, 2)
    h, w = arr.shape[:2]
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    ch = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
