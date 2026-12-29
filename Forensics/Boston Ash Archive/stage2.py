#!/usr/bin/env python3
"""Stage 2: replay the damaged page journal of work/inner.sqlite.
python -E -P stage2.py   -> work/stage2.sqlite"""
import hashlib, itertools, json, sqlite3, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
con = sqlite3.connect((here / "work" / "inner.sqlite").as_uri() + "?mode=ro&immutable=1", uri=True)
cfg = json.loads(con.execute("select value from configuration").fetchone()[0])
P = cfg["modulus"]
pairs = con.execute("select logical, physical from calibration").fetchall()

best = (0, 0, 0)
for (l1, p1), (l2, p2) in itertools.combinations(pairs, 2):
    if l1 != l2:
        a = (p1 - p2) * pow(l1 - l2, -1, P) % P
        b = (p1 - a * l1) % P
        best = max(best, (sum((a * l + b) % P == p for l, p in pairs), a, b))
hits, a, b = best
print(f"address: a={a} b={b}, {hits}/{len(pairs)} calibration rows")

entries = {}
for phys, rev, parent, result, payload, crc in con.execute("select * from journal"):
    if zlib.crc32(payload) == crc:
        entries.setdefault(phys, []).append((rev, bytes(parent), bytes(result), payload))

pages = {}
for phys, expected in con.execute("select physical, expected from page_map"):
    restored = {bytes(12): None}  # digest -> page
    frontier = [bytes(12)]
    while frontier:
        parent = frontier.pop()
        for rev, par, result, payload in entries.get(phys, []):
            if par != parent or result in restored:
                continue
            prev = restored[parent]
            page = payload if prev is None else bytes(x ^ y for x, y in zip(prev, payload))
            if hashlib.sha256(page).digest()[:12] == result:
                restored[result] = page
                frontier.append(result)
    assert bytes(expected) in restored, (phys, len(restored))
    pages[(phys - b) * pow(a, -1, P) % P] = restored[bytes(expected)]

order = sorted(pages)
print("pages:", len(order), "logical range", order[0], order[-1])
blob = b"".join(pages[i] for i in order)[:cfg["length"]]
out = zlib.decompress(blob)
print("inflated", len(out), "sha256 of compressed ok:", hashlib.sha256(blob).hexdigest() == cfg["volume_sha256"],
      "of inflated ok:", hashlib.sha256(out).hexdigest() == cfg["volume_sha256"])
(here / "work" / "stage2.sqlite").write_bytes(out)
print(out[:200])
