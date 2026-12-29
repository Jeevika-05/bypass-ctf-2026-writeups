#!/usr/bin/env python3
"""Rebuild the PALM2 history: brute-force which two PLF2 fragments form each HIX2 payload."""
import collections
import hashlib
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(HERE, "work", "Palimpsest_Index.img"), "rb").read()
SS = 512
LENGTHS = {b"CLK2": 13, b"HIX2": 82, b"PLF2": 25}

records = collections.defaultdict(list)
for off in range(0, len(data), SS):
    s = data[off:off + SS]
    n = LENGTHS.get(s[:4])
    if n and zlib.crc32(s[:n]) == int.from_bytes(s[n:n + 4], "big"):
        records[s[:4]].append((off // SS, s[4:n]))
print({k: len(v) for k, v in records.items()})

frags = [(b[0], int.from_bytes(b[1:5], "big"), b[5:21]) for _, b in records[b"PLF2"]]
pairs = [(a, b, int.from_bytes(a[2] + b[2], "big")) for a in frags for b in frags if a is not b]

nodes = {}
for sector, b in records[b"HIX2"]:
    seq, tick = struct.unpack(">HI", b[:6])
    ident, prev, digest = b[6:14], b[14:46], b[46:78]
    prefix = hashlib.sha256(b[:46])
    mask = int.from_bytes(prev, "big")
    hits = []
    for a, c, joined in pairs:
        payload = (joined ^ mask).to_bytes(32, "big")
        h = prefix.copy()
        h.update(payload)
        if h.digest() == digest:
            hits.append((payload, a, c))
    if hits:
        nodes[digest] = (seq, tick, ident, prev, hits[0], sector, len(hits))
print("HIX2 solved", len(nodes), "of", len(records[b"HIX2"]))

head = data[6:38]
print("superblock hash", head.hex(), "is a node:", head in nodes)
chain = []
cur = head
while cur in nodes:
    chain.append(nodes[cur])
    cur = nodes[cur][3]
chain.reverse()
print("chain length", len(chain), "root prev", cur.hex())
for seq, tick, ident, prev, (payload, a, c), sector, n in chain:
    print(seq, tick, ident.hex(), "A", a[0], a[1], "B", c[0], c[1], payload.hex())

open(os.path.join(HERE, "work", "chain_payload.bin"), "wb").write(b"".join(node[4][0] for node in chain))

# D payloads (index, size, data) form a zlib stream; N payloads are "notation".
chunks = {}
for node in chain:
    p = node[4][0]
    if p[:1] == b"D":
        chunks[p[1]] = p[3:3 + p[2]]
dispatch = zlib.decompress(b"".join(chunks[i] for i in sorted(chunks)))
print("dispatch:", repr(dispatch.decode()))
