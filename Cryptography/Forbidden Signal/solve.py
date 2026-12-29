#!/usr/bin/env python3
"""AES-GCM nonce reuse: recover the GHASH key H and forge a tag.

Usage: python3 solve.py ["transmissions (1).json"]
"""
import json
import sys

R = 0xE1 << 120  # x^128 + x^7 + x^2 + x + 1, in GCM's reflected bit order


def mul(x, y):
    """Multiplication in GF(2^128) as defined by NIST SP 800-38D."""
    z, v = 0, y
    for i in range(127, -1, -1):
        if (x >> i) & 1:
            z ^= v
        v = (v >> 1) ^ R if v & 1 else v >> 1
    return z


def power(x, e):
    result = 1 << 127  # the field element 1
    while e:
        if e & 1:
            result = mul(result, x)
        x = mul(x, x)
        e >>= 1
    return result


def ghash(h, aad, ct):
    pad = lambda b: b + bytes(-len(b) % 16)
    data = pad(aad) + pad(ct)
    data += (8 * len(aad)).to_bytes(8, "big") + (8 * len(ct)).to_bytes(8, "big")
    y = 0
    for i in range(0, len(data), 16):
        y = mul(y ^ int.from_bytes(data[i:i + 16], "big"), h)
    return y


def forge(d):
    b = {k: bytes.fromhex(v) for k, v in d.items()}
    # Same nonce => same E_K(J0), which cancels in tag1 ^ tag2.
    # With empty AAD and one ciphertext block, the length block cancels too:
    #     tag1 ^ tag2 = (ct1 ^ ct2) * H^2
    assert not b["aad1"] and not b["aad2"]
    assert len(b["ct1"]) == len(b["ct2"]) == 16
    num = lambda x: int.from_bytes(x, "big")
    dt = num(b["tag1"]) ^ num(b["tag2"])
    dc = num(b["ct1"]) ^ num(b["ct2"])
    h2 = mul(dt, power(dc, 2**128 - 2))  # dt / dc
    h = power(h2, 2**127)                # square root (unique in GF(2^128))

    mask = num(b["tag1"]) ^ ghash(h, b["aad1"], b["ct1"])  # E_K(J0)
    assert mask ^ ghash(h, b["aad2"], b["ct2"]) == num(b["tag2"])
    tag = mask ^ ghash(h, b["target_aad"], b["target_ct"])
    return h.to_bytes(16, "big"), mask.to_bytes(16, "big"), tag.to_bytes(16, "big")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "transmissions (1).json"
    with open(path) as f:
        h, mask, tag = forge(json.load(f))
    print("H       =", h.hex())
    print("E_K(J0) =", mask.hex())
    print("FLAG: BYPASS_CTF{%s}" % tag.hex())
