#!/usr/bin/env python3
"""Collect CRC-valid LDP3/LDA3 records from the inner capture.
usage: python -I inner.py work/inner.pcap"""
import hashlib, json, os, struct, sys, zlib
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reasm import udp


def load(path):
    control, parts, bad = None, defaultdict(lambda: defaultdict(set)), 0
    for *_, d in udp(path):
        if d[:4] == b"LDC3":
            control = json.loads(d[4:])
        elif d[:4] in (b"LDP3", b"LDA3"):
            seq, part, total, ln = struct.unpack("!HHHH", d[4:12])
            if len(d) != 16 + ln or zlib.crc32(d[:-4]) != struct.unpack("!I", d[-4:])[0]:
                bad += 1
                continue
            parts[(d[:4].decode(), seq, total)][part].add(d[12:-4])
    return control, parts, bad


if __name__ == "__main__":
    control, parts, bad = load(sys.argv[1])
    print("bad crc/len", bad)
    for key in sorted(parts):
        p = parts[key]
        print(key, "parts", sorted(p), "variants", {i: len(v) for i, v in p.items() if len(v) > 1})
