#!/usr/bin/env python3
"""Sanity-check the openssl helpers, then try hash-chain and Python-PRNG XOR keystreams."""
import hashlib
import hmac
import random
from search4 import blob, cmac, ids, low

# RFC 4493 test vector
k = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
assert cmac(k, b"").hex() == "bb1d6929e95937287fa37d129b756746"
print("cmac helper ok")


def chain(h, seed, n):
    out, d = b"", seed
    while len(out) < n:
        d = hashlib.new(h, d).digest()
        out += d
    return out[:n]


def counter(h, key, n, fmt):
    out = b""
    for i in range(n // 16 + 1):
        out += hashlib.new(h, fmt(key, i)).digest()
    return out[:n]


streams = {}
for s in (low, low.hex().encode()):
    for h in ("md5", "sha1", "sha256", "sha512"):
        streams[f"{h} chain {s[:4]}"] = chain(h, s, 512)
        streams[f"{h} key+le32 {s[:4]}"] = counter(h, s, 512, lambda k, i: k + i.to_bytes(4, "little"))
        streams[f"{h} key+str {s[:4]}"] = counter(h, s, 512, lambda k, i: k + str(i).encode())
        streams[f"{h} hmac {s[:4]}"] = counter(h, s, 512, lambda k, i: hmac.digest(k, i.to_bytes(4, "big"), "sha256"))
for seed in (low, low.hex(), int.from_bytes(low, "big"), int.from_bytes(low, "little")):
    random.seed(seed)
    streams[f"randbytes {str(seed)[:8]}"] = random.randbytes(512)
    random.seed(seed)
    streams[f"randint {str(seed)[:8]}"] = bytes(random.randint(0, 255) for _ in range(512))
    random.seed(seed)
    streams[f"randrange256 {str(seed)[:8]}"] = bytes(random.getrandbits(8) for _ in range(512))
for name, ks in streams.items():
    out = bytes(a ^ b for a, b in zip(blob, ks))
    if b"BYPASS" in out or sum(32 <= c < 127 for c in out[:24]) == 24:
        print("HIT", name, out[:160])
print("done")
