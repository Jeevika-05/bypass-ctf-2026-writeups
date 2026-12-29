#!/usr/bin/env python3
"""WLF Midnight Dispatch solver (stdlib only).
usage: python -I solve.py WLF_Midnight_Dispatch.pcap [outfile]"""
import hashlib, json, re, struct, sys, zlib
from collections import defaultdict


def udp_datagrams(path):
    """Yield (src, sport, dst, dport, payload) with IPv4 fragments reassembled."""
    d = open(path, "rb").read()
    e = "<" if d[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
    link = struct.unpack(e + "I", d[20:24])[0]
    skip = {1: 14, 101: 0, 113: 16}[link]
    frags = defaultdict(dict)
    off = 24
    while off + 16 <= len(d):
        cap = struct.unpack(e + "I", d[off + 8:off + 12])[0]
        p = d[off + 16 + skip:off + 16 + cap]
        off += 16 + cap
        ihl = (p[0] & 15) * 4
        total, ipid, fr = struct.unpack("!HHH", p[2:8])
        key = (p[12:16], p[16:20], p[9], ipid)
        start, more, body = (fr & 0x1FFF) * 8, bool(fr & 0x2000), p[ihl:total]
        if start or more:
            g = frags[key]
            g[start] = (body, more)
            body, end, done = b"", 0, False
            while end in g and not done:
                part, more = g[end]
                body += part
                end += len(part)
                done = not more
            if not done:
                continue
            del frags[key]
        if key[2] != 17:
            continue
        sport, dport, length = struct.unpack("!HHH", body[:6])
        src, dst = (".".join(map(str, a)) for a in key[:2])
        yield src, sport, dst, dport, body[8:length]


def main():
    packets = list(udp_datagrams(sys.argv[1]))
    manifest = json.loads(next(p[4] for p in packets if p[4].startswith(b"SRCTRL9\0"))[8:])

    streams = []
    for flow in sorted(manifest["flows"], key=lambda f: f["stream"]):
        masks = {bytes(a ^ b for a, b in zip(bytes.fromhex(x), bytes.fromhex(y)))
                 for x, y in flow["calibration"]}
        assert len(masks) == 1, "calibration pairs disagree"
        mask = masks.pop()
        want = (flow["src"], flow["sport"], flow["dst"], flow["dport"])
        chunks, variants = {}, 0
        for *tup, data in packets:
            if tuple(tup) != want or data[:3] != b"SR9" or len(data) < 14:
                continue
            stream, seq, epoch, length = struct.unpack("!BHBH", data[3:9])
            if (stream != flow["stream"] or epoch != flow["epoch"] or len(data) != 13 + length
                    or zlib.crc32(data[:-4]) != struct.unpack("!I", data[-4:])[0]):
                continue
            index = (seq - flow["first_seq"]) % 65536
            body = bytes(c ^ mask[(index + j) % 8] for j, c in enumerate(data[9:-4]))
            if index in chunks and chunks[index] != body:
                variants += 1
            chunks[index] = body
        blob = b"".join(chunks[i] for i in sorted(chunks))
        ok = hashlib.sha256(blob).hexdigest() == flow["sha256"]
        print(f"stream {flow['stream']}: {len(chunks)} chunks (max index {max(chunks)}), "
              f"{len(blob)}/{flow['length']} bytes, conflicts {variants}, sha256 {'OK' if ok else 'BAD'}")
        streams.append(blob)

    out = bytearray()
    for i in range(max(map(len, streams))):
        out += bytes(s[i] for s in streams if i < len(s))
    plain = zlib.decompress(bytes(out))
    ok = hashlib.sha256(plain).hexdigest() == manifest["archive_sha256"]
    print(f"archive {len(out)} bytes, sha256 {'OK' if ok else 'BAD'}")
    dest = sys.argv[2] if len(sys.argv) > 2 else "work/inner.pcap"
    open(dest, "wb").write(plain)
    print(f"inflated {len(plain)} bytes -> {dest}, head {plain[:64]!r}")
    for m in re.finditer(rb"BYPASS_CTF\{[^}]*\}", plain):
        print(m.group().decode())


if __name__ == "__main__":
    main()
