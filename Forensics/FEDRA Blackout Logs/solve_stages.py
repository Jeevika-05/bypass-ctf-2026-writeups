#!/usr/bin/env python3
"""Layer 3: unlock the PLX4 stages one at a time.

usage (inside work/): python -I ../solve_stages.py archive.bin <sequence> <previous.txt> <outdir>
"""
import hashlib
import json
import os
import struct
import sys
import zlib

archive, seq, prevfile, outdir = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
d = open(archive, "rb").read()

parts = {}
for i in range(0, len(d), 512):
    s = d[i:i + 512]
    if s[:4] != b"PLX4":
        continue
    q, part, total, size = struct.unpack_from(">HHHH", s, 4)
    end = 12 + size
    if end + 4 <= 512 and zlib.crc32(s[:end]) == int.from_bytes(s[end:end + 4], "big"):
        parts.setdefault(q, {}).setdefault((part, total), set()).add(s[12:end])

blob = bytearray()
chunks = parts[seq]
total = max(t for _, t in chunks)
variants = {k: len(v) for k, v in chunks.items() if len(v) > 1}
print(f"sequence {seq}: {len(chunks)}/{total} parts, duplicated parts: {variants}")
for p in range(total):
    (only,) = chunks[(p, total)]
    blob += only

previous = open(prevfile, "rb").read().rstrip(b"\n")
key = b"BA" + struct.pack(">I", seq) + previous
plain = bytes(x ^ y for x, y in zip(blob, hashlib.shake_256(key).digest(len(blob))))
out = zlib.decompress(plain)
os.makedirs(outdir, exist_ok=True)
open(os.path.join(outdir, "stage.bin"), "wb").write(out)

if out[:4] != b"PLR4":
    print("TERMINAL:", out)
    sys.exit()
pos, rec = 4, 0
while pos < len(out):
    hlen, nfiles = struct.unpack_from(">II", out, pos)
    pos += 8
    print(f"--- record {rec}")
    print(json.dumps(json.loads(out[pos:pos + hlen]), indent=1))
    pos += hlen
    rdir = os.path.join(outdir, f"r{rec}")
    os.makedirs(rdir, exist_ok=True)
    for _ in range(nfiles):
        nlen, size = struct.unpack_from(">HI", out, pos)
        pos += 6
        name = os.path.basename(out[pos:pos + nlen].decode())
        pos += nlen
        open(os.path.join(rdir, name), "wb").write(out[pos:pos + size])
        pos += size
        print("file:", name, size)
    rec += 1
