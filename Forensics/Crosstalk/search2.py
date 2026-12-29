#!/usr/bin/env python3
"""Key/IV pairings and passphrase derivations, using the flag and PKCS7 padding as tests."""
import hashlib
import os
import subprocess

from solve import HERE, txids
from search import run, xor

ids = txids(os.path.join(HERE, "capture.pcap"))
low = bytes(i & 0xFF for i in ids)
high = bytes(i >> 8 for i in ids)
blob = open(os.path.join(HERE, "dump.bin"), "rb").read()

seeds = {"low": low, "high": high, "lowhex": low.hex().encode(), "LOWHEX": low.hex().upper().encode(),
         "decoy": b"not_the_real_channel", "decoyhex": b"not_the_real_channel".hex().encode()}
keys = {}
for n, s in seeds.items():
    if len(s) in (16, 32):
        keys[n] = s
    for h in ("md5", "sha1", "sha256"):
        d = hashlib.new(h, s).digest()
        keys[f"{h}({n})"] = d[:16]
        if len(d) >= 32:
            keys[f"{h}({n})-32"] = d[:32]
keys.update({"high+low": high + low, "low+high": low + high,
             "xor": xor(low, high), "ids-le": b"".join(i.to_bytes(2, "little") for i in ids)})
ivs = {"zero": bytes(16), "low": low, "high": high, "md5low": hashlib.md5(low).digest(),
       "md5high": hashlib.md5(high).digest()}


def report(label, out):
    n = out[-1] if out else 0
    padded = 2 <= n <= 16 and out.endswith(bytes([n]) * n)
    printable = sum(32 <= c < 127 for c in out) / max(len(out), 1)
    if b"BYPASS" in out or padded or printable > 0.75:
        print("HIT", label, "padded" if padded else "", round(printable, 2), out[:120])


for kn, k in keys.items():
    if len(k) not in (16, 32):
        continue
    bits = len(k) * 8
    ecb = run(f"aes-{bits}-ecb", blob, k)
    report(f"{kn} ecb", ecb)
    for ivn, iv in {**ivs, "first16": blob[:16]}.items():
        body = blob[16:] if ivn == "first16" else blob
        dec = ecb[16:] if ivn == "first16" else ecb
        report(f"{kn} cbc iv={ivn}", xor(dec, iv + body))
        for mode in ("ctr", "cfb", "ofb"):
            report(f"{kn} {mode} iv={ivn}", run(f"aes-{bits}-{mode}", body, k, iv))
    report(f"{kn} rc4", run("rc4", blob, k))
    stream = b"".join(hashlib.sha256(k + i.to_bytes(4, "big")).digest() for i in range(16))
    report(f"{kn} sha256-stream", xor(blob, stream))

# openssl enc -k <passphrase> -nosalt
for n, s in seeds.items():
    try:
        pw = s.decode("ascii")
    except UnicodeDecodeError:
        continue
    for c in ("aes-128-cbc", "aes-256-cbc", "aes-256-ecb", "aes-256-ctr", "rc4"):
        for md in ("md5", "sha256"):
            for extra in ([], ["-pbkdf2"]):
                cmd = ["openssl", "enc", "-d", "-" + c, "-pass", "pass:" + pw, "-nosalt", "-nopad", "-md", md,
                       "-provider", "default", "-provider", "legacy"] + extra
                report(f"pass={n} {c} {md} {extra}", subprocess.run(cmd, input=blob, capture_output=True).stdout)
print("done")
