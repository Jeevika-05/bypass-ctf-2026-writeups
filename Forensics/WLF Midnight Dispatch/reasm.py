#!/usr/bin/env python3
"""Reassemble IPv4 fragments and print the capture's own manifest (SRCTRL9).
usage: python -I reasm.py work/WLF_Midnight_Dispatch.pcap"""
import struct, sys, os
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcap_look import packets

def datagrams(path):
    """yield (first packet no, last packet no, src, dst, proto, ipid, ip payload)"""
    frags = defaultdict(dict); meta = {}
    for n, t, link, f in packets(path):
        p = f[14:] if link == 1 else f[16:] if link == 113 else f
        ihl = (p[0] & 15) * 4
        total, ipid, fr = struct.unpack("!HHH", p[2:8])
        src, dst, proto = p[12:16], p[16:20], p[9]
        off, mf, body = (fr & 0x1fff) * 8, bool(fr & 0x2000), p[ihl:total]
        key = (src, dst, proto, ipid)
        if not mf and off == 0:
            yield n, n, ".".join(map(str, src)), ".".join(map(str, dst)), proto, ipid, body
            continue
        g = frags[key]; g[off] = (body, mf); meta.setdefault(key, [n, n])[1] = n
        end = 0; buf = b""
        while end in g:
            b, more = g[end]; buf += b; end += len(b)
            if not more:
                first, last = meta.pop(key); del frags[key]
                yield first, last, ".".join(map(str, src)), ".".join(map(str, dst)), proto, ipid, buf
                break
    if frags:
        print("incomplete fragment groups:", len(frags), file=sys.stderr)

def udp(path):
    for first, last, src, dst, proto, ipid, body in datagrams(path):
        if proto == 17:
            sp, dp, ln, ck = struct.unpack("!HHHH", body[:8])
            yield first, last, src, sp, dst, dp, body[8:ln]

if __name__ == "__main__":
    all_ = list(udp(sys.argv[1]))
    print("datagrams", len(all_))
    print(Counter((s, dp, d[:4]) for _, _, s, sp, _, dp, d in all_ if d.startswith((b"SR9", b"SRCT"))))
    print(Counter((s, dp, len(d)) for _, _, s, sp, _, dp, d in all_ if not d.startswith(b"SR")).most_common(20))
    for _, _, s, sp, _, dp, d in all_:
        if d.startswith(b"SRCTRL9"):
            open("work/manifest.json", "wb").write(d.split(b"\0", 1)[1])
            print(s, sp, dp, len(d))
