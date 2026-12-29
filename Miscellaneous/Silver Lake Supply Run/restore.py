#!/usr/bin/env python3
"""Open the sealed archive with the token from the last docket.  python restore.py"""
import base64, hashlib, hmac, json, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
data = json.loads((here / "Silver_Lake_Supply_Run.txt").read_text(encoding="utf-8"))
token = (here / "work" / "pages" / "p44.txt").read_bytes().strip()
d = data["sealed_archive"]["descriptor"]
ct = base64.b64decode(data["sealed_archive"]["data"])
key, nonce = hashlib.sha256(token).digest(), bytes.fromhex(d["nonce"])
stream = b"".join(hmac.new(key, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
                  for i in range((len(ct) + 31) // 32))
plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))
assert hashlib.sha256(plain).hexdigest() == d["sha256"], "digest mismatch"
(here / "work" / "archive.txt").write_bytes(plain)
print(len(plain), "bytes -> work/archive.txt")
