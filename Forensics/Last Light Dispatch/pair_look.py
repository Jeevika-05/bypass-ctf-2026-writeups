#!/usr/bin/env python3
"""Pair each 53001 packet with the other packets sharing its IP ID. usage: pair_look.py FILE"""
import sys
from collections import defaultdict, Counter
from pcap_look import packets, parse

pk = [(t, parse(f)) for t, f in packets(sys.argv[1])]
by = defaultdict(list)
for i, (t, p) in enumerate(pk):
    by[p["id"]].append((i, t, p))
print("ids", len(by), Counter(len(v) for v in by.values()))
for k in [6, 7, 9, 11, 12, 604, 773, 1198, 1935, 2053, 1][:11]:
    print("== id", k)
    for i, t, p in by[k]:
        d = p["payload"]
        print("  ", i, round(t % 1000, 4), p["src"], p["sport"], p["dport"], p["ttl"], p["tos"], p["frag"], len(d), d[:40].hex(" "))
