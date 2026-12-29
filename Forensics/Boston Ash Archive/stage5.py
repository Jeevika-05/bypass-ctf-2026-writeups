#!/usr/bin/env python3
"""Stage 5: walk the hash-chained journal of work/evidence.sqlite back from the trusted terminal and
open the record chain. python -E -P stage5.py"""
import hashlib, json, sqlite3, struct, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
con = sqlite3.connect((here / "work" / "evidence.sqlite").as_uri() + "?mode=ro&immutable=1", uri=True)
cfg = json.loads(con.execute("select value from configuration").fetchone()[0])

nodes = {}
for seq, rev, parent, digest, payload, crc, state in con.execute("select * from journal"):
    calc = hashlib.sha256(struct.pack(">HH", seq, rev) + bytes.fromhex(parent) + payload).hexdigest()[:32]
    if calc == digest and zlib.crc32(payload) == crc:
        nodes[digest] = (seq, rev, parent, payload, state)

chain, cur = [], cfg["terminal"]
while cur != "0" * 32:
    seq, rev, parent, payload, state = nodes[cur]
    chain.append((seq, rev, payload, state))
    cur = parent
chain.reverse()


def packets():
    """Ciphertext records, fragments joined in part order (CRC-valid ones only)."""
    parts = {}
    for seq, part, total, payload, crc in con.execute("select * from archive"):
        if zlib.crc32(payload) == crc:
            parts.setdefault(seq, {}).setdefault(part, set()).add(payload)
    return parts


if __name__ == "__main__":
    for seq, rev, payload, state in chain:
        print(seq, rev, state, payload)
    print("joined:", b"".join(p for _, _, p, _ in chain))
    pk = packets()
    print("records:", {s: {k: [len(x) for x in v] for k, v in sorted(p.items())} for s, p in sorted(pk.items())})
