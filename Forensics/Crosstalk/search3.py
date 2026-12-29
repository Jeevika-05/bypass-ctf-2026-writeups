#!/usr/bin/env python3
"""Other 128-bit ciphers, rotated XOR, and CTR/GCM with the nonce anywhere in the blob."""
import os
import struct
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
pcap = open(os.path.join(HERE, "capture.pcap"), "rb").read()
ids = [struct.unpack_from(">H", pcap, 24 + 128 * i + 16 + 42)[0] for i in range(16)]
low = bytes(i & 0xFF for i in ids)
blob = open(os.path.join(HERE, "dump.bin"), "rb").read()


def run(cipher, data, key, iv=None):
    cmd = ["openssl", "enc", "-d", "-" + cipher, "-K", key.hex(), "-nopad",
           "-provider", "default", "-provider", "legacy"]
    if iv is not None:
        cmd += ["-iv", iv.hex()]
    return subprocess.run(cmd, input=data, capture_output=True).stdout


def report(label, out):
    n = out[-1] if out else 0
    padded = 2 <= n <= 16 and out.endswith(bytes([n]) * n)
    printable = sum(32 <= c < 127 for c in out) / max(len(out), 1)
    if b"BYPASS" in out or padded or printable > 0.75:
        print("HIT", label, "padded" if padded else "", round(printable, 2), out[:120])


for r in range(16):
    k = low[r:] + low[:r]
    report(f"xor rot={r}", bytes(b ^ k[i % 16] for i, b in enumerate(blob)))
    report(f"sub rot={r}", bytes((b - k[i % 16]) & 255 for i, b in enumerate(blob)))
    report(f"add rot={r}", bytes((b + k[i % 16]) & 255 for i, b in enumerate(blob)))

for name, bs in (("bf", 8), ("cast5", 8), ("des-ede", 8), ("idea", 8), ("rc2", 8), ("camellia-128", 16),
                 ("sm4", 16), ("seed", 16), ("aria-128", 16)):
    ecb_name = "des-ede" if name == "des-ede" else name + "-ecb"
    ecb = run(ecb_name, blob, low)
    if len(ecb) < 500:
        print("unavailable", name)
        continue
    report(f"{name} ecb", ecb)
    report(f"{name} cbc zero", bytes(a ^ b for a, b in zip(ecb, bytes(bs) + blob)))
    report(f"{name} cbc first", bytes(a ^ b for a, b in zip(ecb[bs:], blob)))

# CTR / GCM with a 16- or 12-byte nonce taken from any position
for p in range(0, 501):
    for n, tail in ((16, b""), (12, b"\0\0\0\2"), (12, b"\0\0\0\0"), (12, b"\0\0\0\1"), (8, bytes(8))):
        iv = blob[p:p + n] + tail
        if len(iv) != 16:
            continue
        body = blob[p + n:] if p < 64 else blob[:p]
        if len(body) >= 16:
            out = run("aes-128-ctr", body, low, iv)
            if b"BYPASS" in out or (len(out) > 24 and sum(32 <= c < 127 for c in out[:24]) == 24):
                print("HIT ctr nonce@", p, n, tail.hex(), out[:120])
print("done")
