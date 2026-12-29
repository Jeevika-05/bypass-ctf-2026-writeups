#!/usr/bin/env python3
"""Decrypt the aSTr record chain.
usage: python records.py open N "<previous answers, LF joined>"  -> writes records/NNN.html"""
import hashlib, struct, sys, zlib, pathlib
HERE = pathlib.Path(__file__).parent
PNG = HERE / "Aster_Meridian.png"

def chunks():
    d = PNG.read_bytes(); i = 8; out = {}
    while i < len(d):
        n = struct.unpack(">I", d[i:i+4])[0]
        if d[i+4:i+8] == b"aSTr":
            body = d[i+8:i+8+n]; out[struct.unpack(">I", body[:4])[0]] = body[4:]
        i += 12 + n
    return out

def decrypt(seq, previous):
    ct = chunks()[seq]
    ks = hashlib.shake_256(b"AM" + struct.pack(">I", seq) + previous.encode()).digest(len(ct))
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))

if __name__ == "__main__":
    n = int(sys.argv[2]); html = decrypt(n, sys.argv[3])
    (HERE / "records").mkdir(exist_ok=True)
    (HERE / "records" / f"{n:03d}.html").write_bytes(html)
    print(len(html), "bytes -> records/%03d.html" % n)
