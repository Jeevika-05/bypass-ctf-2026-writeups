#!/usr/bin/env python3
"""Compare PLX4 sectors that fail their CRC with the good sector of the same (seq, part)."""
import collections
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(HERE, "work", "Palimpsest_Index.img"), "rb").read()
SS = 512
good, bad = {}, []
for i in range(len(data) // SS):
    s = data[i * SS:(i + 1) * SS]
    if not s.startswith(b"PLX4"):
        continue
    seq, part, total, size = struct.unpack(">4H", s[4:12])
    end = 12 + size
    ok = end + 4 <= SS and zlib.crc32(s[:end]) == int.from_bytes(s[end:end + 4], "big")
    if ok:
        good[(seq, part)] = (i, total, size, s)
    else:
        bad.append((i, seq, part, total, size, s))
print("good", len(good), "bad", len(bad))
print("bad by seq", sorted(collections.Counter(b[1] for b in bad).items()))
stats = collections.Counter()
for i, seq, part, total, size, s in bad:
    g = good.get((seq, part))
    if not g:
        stats["no good twin"] += 1
        continue
    gi, gt, gs, gsec = g
    diff = [k for k in range(min(512, 16 + max(size, gs))) if s[k] != gsec[k]]
    stats[(gt == total, gs == size, len(diff) if len(diff) < 8 else "many")] += 1
print(stats)
for i, seq, part, total, size, s in bad[:12] + [b for b in bad if b[1] >= 58]:
    g = good.get((seq, part))
    diff = [k for k in range(min(512, 16 + size)) if g and s[k] != g[3][k]]
    print("sector", i, "seq", seq, "part", part, "/", total, "size", size, "good sector", g and g[0], "ndiff", len(diff), "first", diff[:6])
print("=== XOR of the differing byte, in sector order and in (seq, part) order")
rows = []
for i, seq, part, total, size, s in bad:
    gsec = good[(seq, part)][3]
    k = next(k for k in range(512) if s[k] != gsec[k])
    rows.append((i, seq, part, k, s[k] ^ gsec[k], s[k], gsec[k]))
print("sector order", bytes(r[4] for r in rows))
print("seq order   ", bytes(r[4] for r in sorted(rows, key=lambda r: (r[1], r[2]))))
print("xor values", collections.Counter(r[4] for r in rows).most_common(10))
