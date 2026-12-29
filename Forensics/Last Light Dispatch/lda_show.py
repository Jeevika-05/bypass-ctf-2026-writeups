#!/usr/bin/env python3
"""Show every packet of chosen LDA3 groups. usage: lda_show.py FILE SEQ..."""
import sys, struct
from pcap_look import packets, parse

pk = [(t, parse(f)) for t, f in packets(sys.argv[1])]
for want in map(int, sys.argv[2:]):
    print("== seq", want)
    for i, (t, p) in enumerate(pk):
        d = p["payload"]
        if p["sport"] == 53001 and d[:4] == b"LDA3" and struct.unpack_from(">H", d, 4)[0] == want:
            print(i, p["id"], len(d), "idx", struct.unpack_from(">H", d, 6)[0], d[8:40].hex(" "), "...", d[-8:].hex(" "))
