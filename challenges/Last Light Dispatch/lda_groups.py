#!/usr/bin/env python3
"""Group LDA3 packets by header fields. usage: lda_groups.py FILE"""
import sys, struct, zlib
from collections import Counter, defaultdict
from pcap_look import packets, parse

pk = [(t, parse(f)) for t, f in packets(sys.argv[1])]
lda = [(i, p["id"], p["payload"]) for i, (t, p) in enumerate(pk) if p["sport"] == 53001 and p["payload"][:4] == b"LDA3"]
g = defaultdict(list)
for i, ipid, d in lda:
    g[struct.unpack_from(">H", d, 4)[0]].append((struct.unpack_from(">H", d, 6)[0], i, ipid, d))
for k in sorted(g):
    v = sorted(g[k], key=lambda x: (x[0], x[1]))
    print("group", k, "n", len(v), "idx", v[0][0], "..", v[-1][0], "distinct idx", len({x[0] for x in v}),
          "distinct pkts", len({x[3] for x in v}), "hdr8-14", Counter(x[3][8:14].hex() for x in v).most_common(3),
          "sizes", Counter(len(x[3]) for x in v).most_common(3))
for i, ipid, d in [x for x in lda if len(x[2]) <= 32]:
    print(i, ipid, d.hex(" "))
