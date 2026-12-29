#!/usr/bin/env python3
"""Reassemble the IPv4 fragments of the dispatch capture into UDP datagrams."""
import struct
from collections import defaultdict
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcap_look import packets


def datagrams(path):
    frags = defaultdict(list)
    for n, (ts, f) in enumerate(packets(path)):
        ip = f[14:]
        ihl = (ip[0] & 15) * 4
        total, ipid, ff = struct.unpack_from(">HHH", ip, 2)
        frags[(ip[12:20], ipid, ip[9])].append(((ff & 0x1FFF) * 8, bool(ff & 0x2000), ip[ihl:total], n))
    out = []
    for (addr, ipid, proto), parts in frags.items():
        parts.sort(key=lambda x: (x[0], x[3]))
        buf, end, notes = bytearray(), None, []
        for off, more, data, n in parts:
            if off > len(buf):
                notes.append(f"gap {len(buf)}..{off}")
                buf.extend(bytes(off - len(buf)))
            elif off < len(buf):
                notes.append("overlap/dup")
                if buf[off:off + len(data)] != data[:len(buf) - off]:
                    notes.append("differs")
            buf[off:off + len(data)] = data
            if not more:
                end = off + len(data)
        if end is None:
            notes.append("no last fragment")
        first = min(x[3] for x in parts)
        ulen, csum = struct.unpack_from(">HH", buf, 4)
        if ulen != len(buf):
            notes.append(f"udp len {ulen} != {len(buf)}")
        pseudo = addr + struct.pack(">BBH", 0, proto, ulen) + bytes(buf[:ulen])
        if len(pseudo) % 2:
            pseudo += b"\0"
        s = sum(struct.unpack(f">{len(pseudo) // 2}H", pseudo))
        while s >> 16:
            s = (s & 0xFFFF) + (s >> 16)
        ok = csum == 0 or s == 0xFFFF
        sport, dport = struct.unpack_from(">HH", buf)
        out.append({"id": ipid, "n": first, "sport": sport, "dport": dport, "payload": bytes(buf[8:ulen]), "ok": ok, "csum": csum, "notes": notes})
    return sorted(out, key=lambda x: x["id"])


if __name__ == "__main__":
    import sys
    from collections import Counter
    d = datagrams(sys.argv[1])
    print("datagrams", len(d), Counter((x["sport"], x["dport"]) for x in d))
    print("checksum ok", Counter(x["ok"] for x in d), "csum zero", sum(x["csum"] == 0 for x in d))
    print("notes", Counter(" ".join(x["notes"]) for x in d))
    print("magic", Counter(x["payload"][:4] for x in d))
    for x in d:
        if x["payload"][:4] == b"LDC3":
            print(x["payload"].decode("utf-8", "replace"))
        elif x["payload"][:4] != b"LDA3" and x["payload"][:4] != b"FILL":
            print(x["id"], x["payload"].hex(" "), x["payload"])
    for x in d[:30]:
        p = x["payload"]
        print(x["id"], x["ok"], len(p), p[:24].hex(" "))
