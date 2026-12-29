#!/usr/bin/env python3
"""Second stage: recover the dispatch, then open BMF3 record n with the previous answers.
python -E -P stage2.py          -> dispatch + record 1
python -E -P stage2.py N        -> record N (needs work/rec/aK.txt for K < N)"""
import hashlib, json, struct, sys, zlib
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
rec = here / "work" / "rec"
rec.mkdir(exist_ok=True)
inner = here / "work" / "Firefly Darkroom.bmp"
data = inner.read_bytes()
tail = data[54 + 98304:]
assert tail[:4] == b"BMF3"
n = struct.unpack_from(">I", tail, 4)[0]
ctl = json.loads(tail[8:8 + n])
pos, packets = 8 + n, []
while pos < len(tail):
    m = struct.unpack_from(">I", tail, pos)[0]
    packets.append(tail[pos + 4:pos + 4 + m])
    pos += 4 + m

px = Image.open(inner).convert("RGB").load()
change = lambda x, y: int(px[x, y][2] != px[128 + x, y][2])
bits = ""
for row in range(ctl["bits"] // 24):
    y = 4 + 6 * row
    cal = change(1, y)
    bits += "".join(str(change(3 + 5 * c, y) ^ cal) for c in range(24))
dispatch = int(bits, 2).to_bytes(len(bits) // 8, "big")
assert zlib.crc32(dispatch) == ctl["dispatch_crc"], dispatch


def open_packet(seq, previous):
    body = packets[seq - 1]
    ks = hashlib.shake_256(ctl["domain"].encode() + struct.pack(">I", seq) + previous).digest(len(body))
    return zlib.decompress(bytes(a ^ b for a, b in zip(body, ks)))


if __name__ == "__main__":
    want = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    print("packets", len(packets), "dispatch:", dispatch.decode(errors="replace"))
    prev = dispatch if want == 1 else (rec / f"a{want - 1}.txt").read_bytes()
    plain = open_packet(want, prev)
    (rec / f"r{want}.html").write_bytes(plain)
    print("record", want, len(plain), "bytes")
    sys.stdout.reconfigure(encoding="utf-8")
    print(plain.decode("utf-8")[:6000])
