#!/usr/bin/env python3
"""Reassemble the inner capture and dump non-random payloads. usage: python -I inner_look.py work/inner.pcap"""
import sys, os
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reasm import udp

all_ = list(udp(sys.argv[1]))
print("datagrams", len(all_))
print(Counter((s, sp, dp, d[:4]) for _, _, s, sp, _, dp, d in all_ if d[:3] in (b"LDA", b"SR9")))
for first, last, s, sp, dst, dp, d in all_:
    if d[:3] == b"LDA" and sp == 53001:
        continue
    printable = sum(32 <= c < 127 for c in d) / max(1, len(d))
    if printable > 0.85 or d[:2] == b"LD":
        print(first, last, s, sp, dp, len(d), d[:6000])
others = Counter((s, sp, dp, len(d)) for _, _, s, sp, _, dp, d in all_ if not d.startswith(b"LDA"))
print("others", others.most_common(10))
