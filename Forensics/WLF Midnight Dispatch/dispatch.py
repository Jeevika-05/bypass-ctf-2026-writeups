#!/usr/bin/env python3
"""Recover the dispatch (LDP3), choosing the variant that matches anchor_sha256.
usage: python -I dispatch.py work/inner.pcap"""
import hashlib, itertools, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inner import load

control, parts, _ = load(sys.argv[1])
p = parts[("LDP3", 0, 6)]
for combo in itertools.product(*[sorted(p[i]) for i in range(6)]):
    blob = b"".join(combo)
    h = hashlib.sha256(blob).hexdigest()
    try:
        text = zlib.decompress(blob)
    except zlib.error as e:
        text = repr(e).encode()
    print("MATCH" if h == control["anchor_sha256"] else "other", h[:16], text)
    if h == control["anchor_sha256"]:
        open("work/dispatch.txt", "wb").write(text)
