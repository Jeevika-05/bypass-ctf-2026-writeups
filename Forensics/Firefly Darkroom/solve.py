#!/usr/bin/env python3
"""Firefly Darkroom: align each negative panel to its reference, read the +1/-1 marks,
decrypt the appended archive. Run from the challenge folder: python -E -P solve.py"""
import hashlib, hmac, json, struct, zlib
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
src = here / "Firefly_Darkroom.bmp"
data = src.read_bytes()
tail = data[struct.unpack_from("<I", data, 2)[0]:]
assert tail[:8] == b"SNTRAIL1"
n = struct.unpack_from("<I", tail, 8)[0]
meta = json.loads(tail[12:12 + n])
blob = tail[12 + n:]

img = Image.open(src).convert("RGB")
px = img.load()
S = 23
# the eight square dihedral transforms (rotations / reflections)
DIHEDRAL = [
    lambda r, c: (r, c),             lambda r, c: (c, S - 1 - r),
    lambda r, c: (S - 1 - r, S - 1 - c), lambda r, c: (S - 1 - c, r),
    lambda r, c: (r, S - 1 - c),     lambda r, c: (S - 1 - r, c),
    lambda r, c: (c, r),             lambda r, c: (S - 1 - c, S - 1 - r),
]

token = b""
for p in meta["panels"]:
    x0 = p["panel"] * 48
    ref = lambda r, c: px[x0 + c, r]
    neg = lambda r, c: px[x0 + S + 2 + c, r]
    anchors = p["anchors"]

    # geometry: transform + cyclic shift that maps every anchor
    geo = []
    for i, d in enumerate(DIHEDRAL):
        shifts = set()
        for r, c, nr, nc in anchors:
            tr, tc = d(r, c)
            shifts.add(((nr - tr) % S, (nc - tc) % S))
        if len(shifts) == 1:
            geo.append((i, shifts.pop()))
    assert len(geo) == 1, (p["panel"], geo)
    i, (dr, dc) = geo[0]

    # colour: for each reference channel, the negative channel + additive offset
    colour = []
    for ch in range(3):
        fits = []
        for j in range(3):
            offs = {(neg(nr, nc)[j] - ref(r, c)[ch]) % 256 for r, c, nr, nc in anchors}
            if len(offs) == 1:
                fits.append((j, offs.pop()))
        assert len(fits) == 1, (p["panel"], ch, fits)
        colour.append(fits[0])

    bits, other = "", 0
    for r, c in p["readout_positions"]:
        tr, tc = DIHEDRAL[i](r, c)
        ch = (r + c) % 3
        j, off = colour[ch]
        diff = (neg((tr + dr) % S, (tc + dc) % S)[j] - off - ref(r, c)[ch]) % 256
        assert diff in (1, 255), (p["panel"], r, c, diff)
        bits += "1" if diff == 1 else "0"
    chunk = int(bits, 2).to_bytes(len(bits) // 8, "big")
    print(f"panel {p['panel']:2d} transform {i} shift ({dr},{dc}) channels {colour} -> {chunk.hex()}")
    token += chunk

token = token.hex()
print("token:", token)

arc = meta["archive"]
key = hashlib.sha256(token.encode()).digest()
nonce = bytes.fromhex(arc["nonce"])
stream = bytearray()
ctr = 0
while len(stream) < len(blob):
    stream += hmac.new(key, nonce + struct.pack(">I", ctr), hashlib.sha256).digest()
    ctr += 1
out = zlib.decompress(bytes(a ^ b for a, b in zip(blob, stream)))
assert len(out) == arc["bytes"] and hashlib.sha256(out).hexdigest() == arc["sha256"]
(here / "work" / arc["filename"]).write_bytes(out)
print("wrote", "work/" + arc["filename"], len(out), "bytes, sha256 ok")
