#!/usr/bin/env python3
"""CRC-check the LDP3/LDA3 records, rebuild the dispatch and the 55 ciphertexts.
usage: container.py FILE.pcap"""
import hashlib, itertools, json, struct, sys, zlib
from collections import defaultdict
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reassemble import datagrams


def digest_of(c):
    try:
        return hashlib.sha256(zlib.decompress(c)).hexdigest()
    except zlib.error:
        return None


def load(path):
    parts, bad, manifest = defaultdict(dict), 0, None
    for d in datagrams(path):
        p = d["payload"]
        if p[:4] == b"LDC3":
            manifest = json.loads(p[4:])
        if p[:4] not in (b"LDA3", b"LDP3") or len(p) < 16:
            continue
        seq, idx, total, n = struct.unpack_from(">HHHH", p, 4)
        if len(p) != 16 + n or zlib.crc32(p[:-4]) != struct.unpack(">I", p[-4:])[0]:
            bad += 1
            continue
        parts[(p[:4], seq, total)].setdefault(idx, [])
        if p[12:-4] not in parts[(p[:4], seq, total)][idx]:
            parts[(p[:4], seq, total)][idx].append(p[12:-4])
    blobs = {}
    for (magic, seq, total), v in parts.items():
        missing = [i for i in range(total) if i not in v]
        if missing:
            print("missing", magic, seq, missing)
            continue
        cands = [b"".join(c) for c in itertools.product(*(v[i] for i in range(total)))]
        if magic == b"LDP3":
            # decoy parts carry valid CRCs too: only the anchor digest picks the real set
            cands = [c for c in cands if manifest["anchor_sha256"] in (hashlib.sha256(c).hexdigest(), digest_of(c))]
        assert len(cands) == 1, (magic, seq, len(cands))
        blobs[(magic, seq)] = cands[0]
    return manifest, blobs, bad


if __name__ == "__main__":
    manifest, blobs, bad = load(sys.argv[1])
    print("rejected", bad, "blobs", len(blobs))
    disp = blobs[(b"LDP3", 0)]
    text = zlib.decompress(disp)
    print(len(disp), hashlib.sha256(disp).hexdigest(), hashlib.sha256(text).hexdigest(), manifest["anchor_sha256"])
    print(text.decode("utf-8", "replace"))
    seq = 1
    key = hashlib.shake_256(manifest["domain"].encode() + struct.pack(">I", seq) + text).digest(len(blobs[(b"LDA3", 1)]))
    pt = zlib.decompress(bytes(a ^ b for a, b in zip(blobs[(b"LDA3", 1)], key)))
    print(len(pt), pt[:4])
    o = 4
    while o < len(pt):
        n = struct.unpack_from("<I", pt, o)[0]
        print(pt[o + 4:o + 4 + n].decode())
        o += 4 + n
