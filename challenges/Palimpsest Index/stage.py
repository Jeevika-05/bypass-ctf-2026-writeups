#!/usr/bin/env python3
"""Open record N of the PLX4 chain: stage.py SEQUENCE "PREVIOUS STRING" [ANSWERS_FILE]."""
import glob
import hashlib
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def open_record(seq, previous):
    path = glob.glob(os.path.join(HERE, "work", "plx4", "%02d_*.bin" % seq))[0]
    blob = open(path, "rb").read()
    key = hashlib.shake_256(b"PI" + struct.pack(">I", seq) + previous.encode()).digest(len(blob))
    return zlib.decompress(bytes(a ^ b for a, b in zip(blob, key)))


def parse(raw):
    """PLR4, then repeated: header_length:u32, file_count:u32, JSON header, files."""
    assert raw[:4] == b"PLR4", raw[:4]
    pos = 4
    puzzles = []
    while pos < len(raw):
        hlen, count = struct.unpack(">II", raw[pos:pos + 8])
        pos += 8
        header = json.loads(raw[pos:pos + hlen])
        pos += hlen
        files = {}
        for _ in range(count):
            nlen, size = struct.unpack(">HI", raw[pos:pos + 6])
            pos += 6
            name = raw[pos:pos + nlen].decode()
            pos += nlen
            files[name] = raw[pos:pos + size]
            pos += size
        puzzles.append((header, files))
    assert pos == len(raw), (pos, len(raw))
    return puzzles


if __name__ == "__main__":
    seq = int(sys.argv[1])
    previous = sys.argv[2]
    if previous.startswith("@"):
        previous = open(previous[1:], encoding="utf-8").read().rstrip("\n")
    out = os.path.join(HERE, "work", "records", "%02d" % seq)
    for number, (header, files) in enumerate(parse(open_record(seq, previous)), 1):
        folder = os.path.join(out, "%02d" % number)
        os.makedirs(folder, exist_ok=True)
        json.dump(header, open(os.path.join(folder, "header.json"), "w", encoding="utf-8"), indent=1)
        print("=== puzzle", number)
        print(json.dumps(header, indent=1, ensure_ascii=False))
        for name, content in files.items():
            open(os.path.join(folder, os.path.basename(name)), "wb").write(content)
            print("-- file", name, len(content))
