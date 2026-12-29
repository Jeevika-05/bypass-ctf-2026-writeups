#!/usr/bin/env python3
"""Reassemble the PLX4 sectors described by the PLV4 record."""
import collections
import json
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(HERE, "work", "Palimpsest_Index.img"), "rb").read()
SS = 512

parts = collections.defaultdict(dict)
bad = 0
dups = collections.Counter()
for off in range(0, len(data), SS):
    s = data[off:off + SS]
    if not s.startswith(b"PLX4"):
        continue
    seq, part, total, size = struct.unpack(">4H", s[4:12])
    end = 12 + size
    if end + 4 > SS or zlib.crc32(s[:end]) != int.from_bytes(s[end:end + 4], "big"):
        bad += 1
        continue
    key = (seq, total)
    body = s[12:end]
    if part in parts[key]:
        dups["same" if parts[key][part] == body else "different"] += 1
    parts[key][part] = body

print("bad crc", bad, "duplicates", dict(dups), "keys", len(parts))
for (seq, total), d in sorted(parts.items()):
    have = sorted(d)
    blob = b"".join(d[p] for p in have)
    note = "complete" if len(d) == total else "missing %d" % (total - len(d))
    if seq in (0, 1) or len(d) != total:
        print(seq, total, len(d), note, len(blob), blob[:32].hex())
print("sequences", sorted({k[0] for k in parts})[:70], "totals", collections.Counter(k[1] for k in parts))

OUT = os.path.join(HERE, "work", "plx4")
os.makedirs(OUT, exist_ok=True)
for (seq, total), d in sorted(parts.items()):
    blob = b"".join(d[p] for p in sorted(d))
    open(os.path.join(OUT, "%02d_%d.bin" % (seq, total)), "wb").write(blob)
