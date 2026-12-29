#!/usr/bin/env python3
"""PyCryptodome-style AEAD layouts: EAX and GCM with a 16-byte nonce, plus ChaCha20 counter=1."""
import hashlib
import os
import struct
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
pcap = open(os.path.join(HERE, "capture.pcap"), "rb").read()
ids = [struct.unpack_from(">H", pcap, 24 + 128 * i + 16 + 42)[0] for i in range(16)]
low = bytes(i & 0xFF for i in ids)
blob = open(os.path.join(HERE, "dump.bin"), "rb").read()


def ssl(args, data):
    return subprocess.run(["openssl"] + args, input=data, capture_output=True).stdout


def enc(cipher, data, key, iv=None, mode="-d"):
    args = ["enc", mode, "-" + cipher, "-K", key.hex(), "-nopad"]
    return ssl(args + (["-iv", iv.hex()] if iv else []), data)


def cmac(key, data):
    out = ssl(["mac", "-cipher", f"AES-{len(key) * 8}-CBC", "-macopt", "hexkey:" + key.hex(), "CMAC"], data)
    return bytes.fromhex(out.decode().strip())


def gmul(x, y):
    z, v = 0, x
    for i in range(127, -1, -1):
        if (y >> i) & 1:
            z ^= v
        v = (v >> 1) ^ (0xE1 << 120) if v & 1 else v >> 1
    return z


def gcm_ctr_iv(key, nonce):
    h = int.from_bytes(enc(f"aes-{len(key) * 8}-ecb", bytes(16), key, mode="-e"), "big")
    pad = bytes(-len(nonce) % 16)
    y = 0
    msg = nonce + pad + bytes(8) + (len(nonce) * 8).to_bytes(8, "big")
    for i in range(0, len(msg), 16):
        y = gmul(y ^ int.from_bytes(msg[i:i + 16], "big"), h)
    return ((y & ~0xFFFFFFFF) | ((y + 1) & 0xFFFFFFFF)).to_bytes(16, "big")


def report(label, out):
    printable = sum(32 <= c < 127 for c in out) / max(len(out), 1)
    if b"BYPASS" in out or printable > 0.75:
        print("HIT", label, round(printable, 2), out[:160])


keys = [low, hashlib.md5(low).digest(), hashlib.sha256(low).digest()]
layouts = {"n16|tag|ct": (blob[:16], blob[32:]), "n16|ct|tag": (blob[:16], blob[16:-16]),
           "tag|n16|ct": (blob[16:32], blob[32:]), "ct|tag|n16": (blob[-16:], blob[:-32]),
           "n12|tag|ct": (blob[:12], blob[28:]), "tag|ct, n=0": (bytes(16), blob[16:]),
           "n8|tag|ct": (blob[:8], blob[24:])}
for k in keys:
    for name, (nonce, ct) in layouts.items():
        c = f"aes-{len(k) * 8}-ctr"
        report(f"eax {len(k)} {name}", enc(c, ct, k, cmac(k, bytes(16) + nonce)))
        report(f"gcm {len(k)} {name}", enc(c, ct, k, gcm_ctr_iv(k, nonce)))
k = hashlib.sha256(low).digest()
for key in (k, low * 2):
    for p in (0, 16):
        report(f"chacha-poly n@{p}", enc("chacha20", blob[p + 12:], key, b"\1\0\0\0" + blob[p:p + 12]))
print("done")
