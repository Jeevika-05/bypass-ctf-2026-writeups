#!/usr/bin/env python3
"""Wider search: offsets, derived keys, extra ciphers. Looks for the flag or a file magic."""
import hashlib
import os
import subprocess
import zlib

from solve import HERE, txids

ids = txids(os.path.join(HERE, "capture.pcap"))
low = bytes(i & 0xFF for i in ids)
blob = open(os.path.join(HERE, "dump.bin"), "rb").read()


def run(cipher, data, key, iv=None):
    cmd = ["openssl", "enc", "-d", "-" + cipher, "-K", key.hex(), "-nopad",
           "-provider", "default", "-provider", "legacy"]
    if iv is not None:
        cmd += ["-iv", iv.hex()]
    return subprocess.run(cmd, input=data, capture_output=True).stdout


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def check(label, out):
    hit = None
    for needle in (b"BYPASS", b"SCTF", b"flag{", b"PK\x03\x04", b"\x89PNG", b"SQLite", b"%PDF"):
        if needle in out:
            hit = needle
    for magic in (b"\x1f\x8b\x08", b"\x78\x9c", b"\x78\xda"):
        if out.startswith(magic):
            try:
                zlib.decompressobj(47).decompress(out)
                hit = magic
            except zlib.error:
                pass
    printable = sum(32 <= c < 127 for c in out) / max(len(out), 1)
    if hit or (len(out) > 16 and printable > 0.75):
        print("HIT", label, hit, round(printable, 2), out[:200])


keys = {"low": low, "low-rev": low[::-1], "high": bytes(i >> 8 for i in ids),
        "md5": hashlib.md5(low).digest(), "sha256-16": hashlib.sha256(low).digest()[:16]}
keys32 = {"sha256": hashlib.sha256(low).digest(), "low*2": low * 2,
          "ids-be": b"".join(i.to_bytes(2, "big") for i in ids),
          "sha256-ids": hashlib.sha256(b"".join(i.to_bytes(2, "big") for i in ids)).digest()}

for kn, k in keys.items():
    for off in range(16):
        body = blob[off:]
        body = body[:len(body) // 16 * 16]
        ecb = run("aes-128-ecb", body, k)
        check(f"{kn} ecb off={off}", ecb)
        check(f"{kn} cbc off={off}", xor(ecb[16:], body))
        check(f"{kn} cbc zero-iv off={off}", ecb[:16])
    check(f"{kn} xor", xor(blob, k * 32))
for kn, k in {**keys, **keys32}.items():
    bits = len(k) * 8
    for off in range(0, 65):
        d = blob[off:]
        check(f"{kn} rc4 off={off}", run("rc4", d, k))
        if len(k) == 16 or len(k) == 32:
            check(f"{kn} ctr{bits} iv@{off}", run(f"aes-{bits}-ctr", blob[off + 16:], k, blob[off:off + 16]))
            check(f"{kn} gcm{bits} nonce@{off}", run(f"aes-{bits}-ctr", blob[off + 12:], k, blob[off:off + 12] + b"\0\0\0\2"))
for kn, k in keys32.items():
    body = blob[: len(blob) // 16 * 16]
    ecb = run("aes-256-ecb", body, k)
    check(f"{kn} aes256-ecb", ecb)
    check(f"{kn} aes256-cbc", xor(ecb[16:], body))
    for off in (0, 8, 12, 16):
        check(f"{kn} chacha20 n12@{off}", run("chacha20", blob[off + 12:], k, b"\0" * 4 + blob[off:off + 12]))
        check(f"{kn} chacha20 iv16@{off}", run("chacha20", blob[off + 16:], k, blob[off:off + 16]))
    check(f"{kn} chacha20 zero", run("chacha20", blob, k, bytes(16)))
print("done")
