#!/usr/bin/env python3
"""Every PALM2 history (not only the one the superblock names), its dispatch, and the CLK2 clocks."""
import collections
import contextlib
import io
import os
import runpy
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(HERE, "chain.py"))
nodes, records, head = g["nodes"], g["records"], g["head"]
prevs = {n[3] for n in nodes.values()}
tips = [d for d in nodes if d not in prevs]
print("superblock head", head.hex()[:16], "tips", len(tips), "multi-hit nodes", sum(n[6] > 1 for n in nodes.values()))
for tip in sorted(tips, key=lambda d: nodes[d][1]):
    chain, cur = [], tip
    while cur in nodes:
        chain.append(nodes[cur])
        cur = nodes[cur][3]
    chain.reverse()
    print("\n=== tip", tip.hex()[:16], "len", len(chain), "root", cur.hex()[:16], "SUPERBLOCK" if tip == head else "")
    print("seq", [c[0] for c in chain])
    print("tick", [c[1] for c in chain])
    print("ids", len({c[2] for c in chain}), sorted({c[2].hex() for c in chain})[:4])
    print("media/local", [(c[4][1][0], c[4][1][1], c[4][2][0], c[4][2][1]) for c in chain][:8])
    chunks, notes = {}, []
    for c in chain:
        p = c[4][0]
        if p[:1] == b"D":
            chunks[p[1]] = p[3:3 + p[2]]
        else:
            notes.append((c[0], p))
    try:
        print("dispatch:", zlib.decompress(b"".join(chunks[i] for i in sorted(chunks))))
    except Exception as e:
        print("zlib failed", e, sorted(chunks))
    print("notation:")
    for s, p in notes:
        print("  ", s, p)
print("\n=== CLK2")
clk = [struct.unpack(">BII", b[:9]) for _, b in records[b"CLK2"]]
for m in sorted({c[0] for c in clk}):
    print("medium", m, sorted((r, l) for mm, r, l in clk if mm == m))
