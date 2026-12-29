#!/usr/bin/env python3
"""First look at the image: header text, non-zero sectors, magic strings."""
import collections
import os
import re
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(HERE, "work", "Palimpsest_Index.img"), "rb").read()
SS = 512
print("size", len(data), "sectors", len(data) // SS, "rem", len(data) % SS)
head = data[:SS].rstrip(b"\0")
print("--- header ---")
print(head.decode("ascii", "backslashreplace"))
print("header tail hex", head[-16:].hex(), "crc32(sector0[:-4])", hex(zlib.crc32(data[:SS - 4])), data[SS - 4:SS].hex())

kinds = collections.Counter()
rows = []
for i in range(len(data) // SS):
    s = data[i * SS:(i + 1) * SS]
    if s.count(0) == SS:
        kinds["zero"] += 1
        continue
    magic = s[:4]
    ok = zlib.crc32(s[:-4]) == int.from_bytes(s[-4:], "big")
    tag = magic.decode("latin1") if re.fullmatch(rb"[A-Z]{3}[0-9A-Z]", magic) else "?"
    kinds[(tag, ok)] += 1
    rows.append((i, tag, ok))
print(kinds)
prev = None
start = 0
runs = []
for i, tag, ok in rows:
    if prev and prev[1:] == (tag, ok) and prev[0] == i - 1:
        prev = (i, tag, ok)
        continue
    if prev:
        runs.append((start, prev[0], prev[1], prev[2]))
    start = i
    prev = (i, tag, ok)
runs.append((start, prev[0], prev[1], prev[2]))
print("runs", len(runs))
for r in runs[:80]:
    print(r)
for m in re.finditer(rb"[A-Z]{3}[0-9]|BYPASS|PK\x03\x04", data):
    pass
print(collections.Counter(m.group() for m in re.finditer(rb"[A-Z]{3}[0-9]|BYPASS|PK\x03\x04", data)))
