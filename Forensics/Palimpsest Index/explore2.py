#!/usr/bin/env python3
"""Dump sample records of each type to find their layout and CRC coverage."""
import os
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(HERE, "work", "Palimpsest_Index.img"), "rb").read()
SS = 512


def sec(i):
    return data[i * SS:(i + 1) * SS]


for tag in (b"CLK2", b"HIX2", b"PLF2", b"PLX4", b"PLV4"):
    idx = [i for i in range(len(data) // SS) if sec(i).startswith(tag)]
    off = [m for m in range(len(data)) if data.startswith(tag, m) and m % SS]
    print("=====", tag, "sector-aligned", len(idx), "unaligned", off[:10])
    for i in idx[:3]:
        s = sec(i)
        print("sector", i, "used", len(s.rstrip(b"\0")))
        print(s.rstrip(b"\0").hex())
        # which prefix length has a CRC32 that follows it?
        hits = [n for n in range(4, SS - 3) if zlib.crc32(s[:n]) == int.from_bytes(s[n:n + 4], "big")]
        print("crc lengths", hits)
print("----- unknown sectors")
for i in (1, 4, 6, 7):
    s = sec(i)
    print(i, len(s.rstrip(b"\0")), s[:48].hex())
