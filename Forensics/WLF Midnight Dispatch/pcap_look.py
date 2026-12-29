#!/usr/bin/env python3
"""Stdlib pcap overview. usage: python -I pcap_look.py work/WLF_Midnight_Dispatch.pcap"""
import struct, sys
from collections import Counter, defaultdict

def packets(path):
    d = open(path, "rb").read()
    e = "<" if d[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
    link = struct.unpack(e + "I", d[20:24])[0]
    off, n = 24, 0
    while off + 16 <= len(d):
        ts, us, cap, orig = struct.unpack(e + "IIII", d[off:off+16])
        n += 1
        yield n, ts + us / 1e6, link, d[off+16:off+16+cap]
        off += 16 + cap

def parse(link, f):
    if link == 1:
        et, p = struct.unpack("!H", f[12:14])[0], f[14:]
    elif link == 101:
        et, p = 0x800, f
    elif link == 113:
        et, p = struct.unpack("!H", f[14:16])[0], f[16:]
    else:
        return None
    if et != 0x800:
        return {"proto": hex(et), "data": p, "src": "", "dst": "", "sp": 0, "dp": 0}
    ihl = (p[0] & 15) * 4
    total = struct.unpack("!H", p[2:4])[0]
    r = {"ipid": struct.unpack("!H", p[4:6])[0], "frag": struct.unpack("!H", p[6:8])[0], "ttl": p[8],
         "src": ".".join(map(str, p[12:16])), "dst": ".".join(map(str, p[16:20])), "sp": 0, "dp": 0}
    proto, q = p[9], p[ihl:total]
    if proto == 6:
        r["sp"], r["dp"], r["seq"], r["ack"] = struct.unpack("!HHII", q[:12])
        r.update(proto="tcp", flags=q[13], data=q[(q[12] >> 4) * 4:])
    elif proto == 17:
        r["sp"], r["dp"] = struct.unpack("!HH", q[:4])
        r.update(proto="udp", data=q[8:])
    elif proto == 1:
        r.update(proto="icmp", type=q[0], data=q[8:])
    else:
        r.update(proto=str(proto), data=q)
    return r

if __name__ == "__main__":
    pk = [(n, t, parse(l, f)) for n, t, l, f in packets(sys.argv[1])]
    print("packets", len(pk), "first", pk[0][1], "last", pk[-1][1])
    conv = defaultdict(list)
    for n, t, r in pk:
        conv[(r["proto"], r["src"], r["sp"], r["dst"], r["dp"])].append((n, t, r))
    print("protocols", Counter(r["proto"] for _, _, r in pk))
    print("flows", len(conv))
    print("dst ports", Counter((r["proto"], r["dp"]) for _, _, r in pk).most_common(20))
    print("hosts", Counter((r["src"], r["dst"]) for _, _, r in pk).most_common(20))
    for k, v in sorted(conv.items(), key=lambda kv: kv[1][0][0])[:60]:
        data = b"".join(r["data"] for _, _, r in v)
        print(k, len(v), "pkts", len(data), "B", v[0][0], data[:80])
