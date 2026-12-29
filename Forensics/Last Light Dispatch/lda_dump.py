#!/usr/bin/env python3
"""Dump non-bulk packets of the 53001 stream in full, plus side flows. usage: lda_dump.py FILE"""
import sys
from collections import Counter
from pcap_look import packets, parse

pk = [(t, parse(f)) for t, f in packets(sys.argv[1])]
main = [(i, t, p) for i, (t, p) in enumerate(pk) if p["sport"] == 53001]
for m in (b"LDP3", b"LDC3", b"FILL", b"LDA3"):
    sel = [(i, p) for i, _, p in main if p["payload"][:4] == m]
    print("=====", m, len(sel), Counter(len(p["payload"]) for _, p in sel).most_common(8))
    for i, p in sel[:12]:
        d = p["payload"]
        print(i, p["id"], len(d), d[:64].hex(" ") if m in (b"LDA3", b"FILL") else d.hex())
        if m in (b"LDP3", b"LDC3"):
            print("      ", d)
side = [(i, p) for i, (t, p) in enumerate(pk) if p["sport"] == 6 and p["dport"] == 12]
print("===== side 6->12")
for i, p in side:
    print(i, p["id"], p["payload"].hex(" "))
print("===== odd short packets outside stream", Counter(len(p["payload"]) for _, p in pk if p["sport"] != 53001))
