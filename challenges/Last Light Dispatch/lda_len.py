#!/usr/bin/env python3
"""Compare header u16 at offset 10 with the data size, per record. usage: lda_len.py FILE"""
import sys, struct
from collections import defaultdict, Counter
from pcap_look import packets, parse

g = defaultdict(lambda: defaultdict(list))
for t, f in packets(sys.argv[1]):
    p = parse(f); d = p["payload"]
    if p["sport"] == 53001 and d[:4] == b"LDA3" and len(d) >= 12:
        s, i, n = struct.unpack_from(">HHH", d, 4)
        g[s][i].append(d)
for s in sorted(g):
    n = struct.unpack_from(">H", g[s][0][0], 8)[0]
    have = sorted(g[s])
    missing = [i for i in range(n) if i not in g[s]]
    conflicts = [i for i in have if len(set(g[s][i])) > 1]
    lens = Counter(struct.unpack_from(">H", d, 10)[0] for i in have for d in g[s][i])
    last = g[s][have[-1]][0]
    print(s, "n", n, "missing", missing[:6], "conflicts", conflicts, "lens", dict(lens), "last idx", have[-1], "datalen", len(last) - 12, "len", struct.unpack_from(">H", last, 10)[0])
