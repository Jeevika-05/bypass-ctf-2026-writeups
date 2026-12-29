#!/usr/bin/env python3
"""Cross Talk: pull the key out of the DNS transaction IDs and try it on dump.bin."""
import os
import re
import struct
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def txids(path):
    data = open(path, "rb").read()
    off, ids = 24, []                                   # skip pcap global header
    while off < len(data):
        incl = struct.unpack_from("<I", data, off + 8)[0]
        pkt = data[off + 16:off + 16 + incl]
        off += 16 + incl
        ihl = (pkt[14] & 0x0F) * 4
        dns = 14 + ihl + 8                              # Ethernet + IP + UDP
        ids.append(struct.unpack_from(">H", pkt, dns)[0])
    return ids


def openssl(cipher, data, key, iv=None):
    cmd = ["openssl", "enc", "-d", "-" + cipher, "-K", key.hex(), "-nopad",
           "-provider", "default", "-provider", "legacy"]
    if iv is not None:
        cmd += ["-iv", iv.hex()]
    p = subprocess.run(cmd, input=data, capture_output=True)
    return p.stdout


ids = txids(os.path.join(HERE, "capture.pcap"))
hi = bytes(i >> 8 for i in ids)
key = bytes(i & 0xFF for i in ids)
print("high bytes:", hi)
print("low bytes :", key.hex())

blob = open(os.path.join(HERE, "dump.bin"), "rb").read()
zero = bytes(16)
tries = {
    "xor": bytes(b ^ key[i % len(key)] for i, b in enumerate(blob)),
    "rc4": openssl("rc4", blob, key),
    "aes-128-ecb": openssl("aes-128-ecb", blob, key),
}
for mode in ("cbc", "ctr", "cfb", "ofb"):
    name = "aes-128-" + mode
    tries[name + " iv=first16"] = openssl(name, blob[16:], key, blob[:16])
    tries[name + " iv=zero"] = openssl(name, blob, key, zero)

for name, out in tries.items():
    m = re.search(rb"BYPASS_CTF\{[^}]*\}", out)
    printable = sum(32 <= b < 127 for b in out) / max(len(out), 1)
    print(f"{name:28s} printable={printable:.2f} head={out[:24]!r}")
    if m:
        print("FLAG:", m.group().decode())
    open(os.path.join(HERE, "work", name.replace(" ", "_").replace("=", "-") + ".bin"), "wb").write(out)
