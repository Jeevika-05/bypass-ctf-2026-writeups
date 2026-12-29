#!/usr/bin/env python3
"""VANTAGE: the S-box is linear, so the whole cipher is affine over GF(2).

E_K(x) = A(x) ^ B(K) ^ c, so E_K(x_i) ^ E_K(x_0) = E_0(x_i) ^ E_0(x_0).
One known keystream block (from the public header) gives every other block.
"""
import importlib.util
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SRC = HERE / "work" if (HERE / "work" / "cipher.py").exists() else HERE

spec = importlib.util.spec_from_file_location("vantage_cipher", SRC / "cipher.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

HEADER = b"vantage-markets:"


def xor(*parts):
    out = bytearray(parts[0])
    for p in parts[1:]:
        for i in range(len(out)):
            out[i] ^= p[i]
    return bytes(out)


# the flaw: the "confusion" layer is linear
assert all(v.SBOX[a ^ b] == v.SBOX[a] ^ v.SBOX[b]
           for a in range(256) for b in range(256))

text = (SRC / "output.txt").read_text()
nonce = bytes.fromhex(re.search(r"nonce\s*=\s*([0-9a-f]+)", text).group(1))
ct = bytes.fromhex(re.search(r"cipher\s*=\s*([0-9a-f]+)", text).group(1))

zero = bytes(16)
ks0 = xor(ct[:16], HEADER)
e0_x0 = v.keystream_block(zero, nonce, 0)

plain = bytearray()
for i in range(0, len(ct), 16):
    ks = xor(ks0, v.keystream_block(zero, nonce, i // 16), e0_x0)
    chunk = ct[i:i + 16]
    plain += xor(chunk, ks)

print(plain.decode(errors="replace"))
