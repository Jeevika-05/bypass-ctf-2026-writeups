#!/usr/bin/env python3
"""Map everything in the image: sector kinds, CRC state, slack, duplicates, every PALM2 history."""
import collections
import hashlib
import json
import os
import re
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(HERE, "work", "Palimpsest_Index.img"), "rb").read()
SS = 512
secs = [data[i:i + SS] for i in range(0, len(data), SS)]
print("=== sector 0 ===")
print(secs[0].rstrip(b"\0"))


def used(s):
    m = s[:4]
    if m == b"CLK2":
        return 13
    if m == b"HIX2":
        return 82
    if m == b"PLF2":
        return 25
    if m == b"PLX4":
        return 12 + struct.unpack(">H", s[10:12])[0]
    return None


kinds = collections.Counter()
slack = collections.Counter()
others = []
for i, s in enumerate(secs):
    n = used(s)
    if s.count(0) == SS:
        kinds["zero"] += 1
    elif n is None:
        kinds["other " + repr(s[:4])] += 1
        others.append(i)
    else:
        ok = n + 4 <= SS and zlib.crc32(s[:n]) == int.from_bytes(s[n:n + 4], "big")
        kinds[(s[:4].decode(), "ok" if ok else "BADCRC")] += 1
        if s[n + 4:].strip(b"\0"):
            slack[s[:4].decode()] += 1
print("=== kinds")
for k, v in sorted(kinds.items(), key=str)[:40]:
    print(k, v)
print("slack non-zero:", dict(slack))
print("other sectors:", len(others), others[:30])
for i in others[:8]:
    print(i, len(secs[i].rstrip(b"\0")), secs[i][:64])
print("=== PLV4 full")
for i, s in enumerate(secs):
    if s.startswith(b"PLV4"):
        print(i, s.rstrip(b"\0"))
print("=== strings")
for pat in (rb"PLV\d", rb"PLX\d", rb"PLF\d", rb"HIX\d", rb"CLK\d", rb"PLR\d", rb"PALM\d", rb"BYPASS", rb"DISPATCH"):
    hits = [m.start() for m in re.finditer(pat, data)]
    if hits:
        print(pat, len(hits), "unaligned", [h for h in hits if h % SS][:10])
print("=== non-other kinds")
for k, v in kinds.items():
    if not str(k).startswith("other"):
        print(k, v)
print("=== slack samples")
for tag in (b"PLF2", b"HIX2", b"CLK2"):
    idx = [i for i, s in enumerate(secs) if s.startswith(tag)]
    for i in idx[:4]:
        n = used(secs[i])
        t = secs[i][n + 4:]
        print(tag.decode(), i, len(t.rstrip(b"\0")), t[:80].hex())
