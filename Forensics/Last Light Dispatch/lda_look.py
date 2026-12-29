#!/usr/bin/env python3
"""Inspect the LDA3 stream and the small side flows."""
import sys
from collections import Counter
from pcap_look import packets, parse

pk = [(t, parse(f)) for t, f in packets(sys.argv[1])]
main = [(i, t, p) for i, (t, p) in enumerate(pk) if p.get("sport") == 53001]
print("magic", Counter(p["payload"][:4] for _, _, p in main))
print("lengths", Counter(len(p["payload"]) for _, _, p in main).most_common(10))
for off in range(4, 14):
    c = Counter(p["payload"][off] for _, _, p in main)
    print("byte", off, "distinct", len(c), c.most_common(5))
for i, t, p in main[:40]:
    print(i, p["id"], p["payload"][:24].hex(" "), len(p["payload"]))
print("---- side flow 6->12 and other sizes")
for i, (t, p) in enumerate(pk):
    if p["sport"] == 6 or len(p["payload"]) not in (352,) and p["sport"] != 53001:
        print(i, p["sport"], p["dport"], p["id"], p["ttl"], len(p["payload"]), p["payload"].hex()[:200], p["payload"][:80])
