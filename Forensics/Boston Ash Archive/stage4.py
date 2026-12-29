#!/usr/bin/env python3
"""Stage 4: decrypt the sealed_evidence blob of the original database with the dispatch token.
python -E -P stage4.py   -> work/evidence.sqlite"""
import hashlib, hmac, json, sqlite3, struct, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
con = sqlite3.connect((here / "work" / "Boston_Ash_Archive.sqlite").as_uri() + "?mode=ro&immutable=1", uri=True)
desc, data = con.execute("select description, data from sealed_evidence").fetchone()
d = json.loads(desc)
token = (here / "work" / "dispatch.txt").read_bytes()
key = hashlib.sha256(token).digest()
stream, ctr = bytearray(), 0
while len(stream) < len(data):
    stream += hmac.new(key, bytes.fromhex(d["nonce"]) + struct.pack(">I", ctr), hashlib.sha256).digest()
    ctr += 1
out = zlib.decompress(bytes(a ^ b for a, b in zip(data, stream)))
assert len(out) == d["bytes"] and hashlib.sha256(out).hexdigest() == d["sha256"]
(here / "work" / "evidence.sqlite").write_bytes(out)
print("wrote work/evidence.sqlite", len(out), "bytes, sha256 ok")
