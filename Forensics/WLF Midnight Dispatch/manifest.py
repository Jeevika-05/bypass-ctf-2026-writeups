#!/usr/bin/env python3
"""Dump the 192.0.2.1 packets (plaintext side channel). usage: python -I manifest.py work/WLF_Midnight_Dispatch.pcap"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcap_look import packets, parse

for n, t, l, f in packets(sys.argv[1]):
    r = parse(l, f)
    if r["src"] == "192.0.2.1":
        print(n, f"{t-1700000000:.6f}", r["sp"], r["dp"], r["ipid"], r["frag"], r["ttl"], len(r["data"]), r["data"])
