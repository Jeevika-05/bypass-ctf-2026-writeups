#!/usr/bin/env python3
"""Pick the complete chains out of the verified records and decode their D/N payloads."""
import contextlib
import io
import runpy
import sys
import zlib

with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(__file__.replace("solve_final.py", "solve_chain.py"))
solved, chains = g["solved"], g["chains"]

parents = {v[2] for v in solved.values()}
tips = [h for h in solved if h not in parents]
print("chain lengths:", sorted(len(chains(t)) for t in tips))
for tip in tips:
    path = chains(tip)
    payloads = [r[3] for r in path]
    kinds = "".join(chr(p[0]) if p[:1] in (b"D", b"N") else "?" for p in payloads)
    if len(path) < 24:  # five forks reach the last committed sequence number
        continue
    print(f"\n== tip seq {path[-1][0]}, {len(path)} records, types {kinds}")
    for r in path:
        print(f"  {r[0]:2} {r[1]} {r[3]!r}")
    parts = {p[1]: p[3:3 + p[2]] for p in payloads if p[:1] == b"D"}
    stream = b"".join(parts[i] for i in sorted(parts))
    try:
        d = zlib.decompressobj()
        out = d.decompress(stream)
        print("  indices:", sorted(parts), "complete:", d.eof)
        print("  DECODED:", out)
    except zlib.error as e:
        print("  indices:", sorted(parts), "zlib:", e)
