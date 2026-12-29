#!/usr/bin/env python3
"""Stdlib pcap overview: protocols, conversations, payload samples.
usage: pcap_look.py FILE.pcap"""
import socket, struct, sys
from collections import Counter, defaultdict


def packets(path):
    d = open(path, "rb").read()
    o = 24
    while o + 16 <= len(d):
        ts, us, inc, orig = struct.unpack_from("<IIII", d, o)
        o += 16
        yield ts + us / 1e6, d[o:o + inc]
        o += inc


def parse(frame):
    eth = struct.unpack_from(">H", frame, 12)[0]
    if eth != 0x0800:
        return {"proto": f"eth{eth:04x}", "payload": frame[14:]}
    ip = frame[14:]
    ihl = (ip[0] & 15) * 4
    total = struct.unpack_from(">H", ip, 2)[0]
    p = {"src": socket.inet_ntoa(ip[12:16]), "dst": socket.inet_ntoa(ip[16:20]),
         "id": struct.unpack_from(">H", ip, 4)[0], "ttl": ip[8], "tos": ip[1],
         "frag": struct.unpack_from(">H", ip, 6)[0], "trail": frame[14 + total:]}
    l4 = ip[ihl:total]
    proto = ip[9]
    if proto == 17:
        sp, dp = struct.unpack_from(">HH", l4)
        p.update(proto="udp", sport=sp, dport=dp, payload=l4[8:])
    elif proto == 6:
        sp, dp, seq, ack = struct.unpack_from(">HHII", l4)
        off = (l4[12] >> 4) * 4
        p.update(proto="tcp", sport=sp, dport=dp, seq=seq, ack=ack, flags=l4[13], payload=l4[off:])
    elif proto == 1:
        p.update(proto="icmp", type=l4[0], code=l4[1], payload=l4[8:])
    else:
        p.update(proto=f"ip{proto}", payload=l4)
    return p


if __name__ == "__main__":
    pk = [(t, parse(f)) for t, f in packets(sys.argv[1])]
    print("packets", len(pk), "span", pk[-1][0] - pk[0][0])
    print(Counter(p["proto"] for _, p in pk))
    conv = defaultdict(list)
    for t, p in pk:
        conv[(p["proto"], p.get("src"), p.get("sport"), p.get("dst"), p.get("dport"))].append((t, p))
    print("conversations", len(conv))
    for k, v in sorted(conv.items(), key=lambda kv: -len(kv[1]))[:60]:
        total = sum(len(p["payload"]) for _, p in v)
        print(k, "n", len(v), "bytes", total, "first", v[0][1]["payload"][:90])
    print("trailers", Counter(len(p.get("trail", b"")) for _, p in pk))
