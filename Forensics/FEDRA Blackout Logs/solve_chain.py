#!/usr/bin/env python3
"""Layer 2: recover the committed operation log from the BLKT2 archive (run after solve.py)."""
import hashlib
import struct
import sys
import zlib
from collections import Counter

d = open(sys.argv[1] if len(sys.argv) > 1 else "archive.bin", "rb").read()
sectors = [d[i:i + 512] for i in range(0, len(d), 512)]


def valid(magic, size):
    """Bodies of sectors with this magic whose trailing CRC32 (big endian) matches."""
    return [s[4:size] for s in sectors
            if s[:4] == magic and zlib.crc32(s[:size]) == int.from_bytes(s[size:size + 4], "big")]


index = [struct.unpack(">HI8s32s32s", b) for b in valid(b"HIX2", 82)]
frags = sorted({struct.unpack(">BI16s", b) for b in valid(b"PLF2", 25)})
print(f"index records: {len(index)}, fragments: {len(frags)}")

# payload = (A|B) XOR prev, digest = SHA256(seq|tick|id|prev|payload)
solved = {}
for seq, tick, ident, prev, digest in index:
    head = struct.pack(">HI8s32s", seq, tick, ident, prev)
    for a in frags:
        for b in frags:
            payload = bytes(x ^ y for x, y in zip(a[2] + b[2], prev))
            if hashlib.sha256(head + payload).digest() == digest:
                solved[digest] = (seq, tick, prev, payload, a[:2], b[:2])
print(f"index records with matching fragments: {len(solved)}")
print("per seq:", sorted(Counter(v[0] for v in solved.values()).items()))


def chains(digest):
    """Walk back along prev links from one record."""
    path = []
    while digest in solved:
        path.append(solved[digest])
        digest = solved[digest][2]
    return path[::-1]


children = {v[2] for v in solved.values()}
for tip in sorted((h for h in solved if h not in children), key=lambda h: solved[h][0]):
    path = chains(tip)
    print(f"\n== chain ending seq {path[-1][0]}, {len(path)} records, starts at seq {path[0][0]} ==")
    for seq, tick, _, payload, a, b in path:
        print(seq, tick, a, b, payload)
