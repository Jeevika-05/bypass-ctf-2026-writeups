#!/usr/bin/env python3
"""FEDRA Blackout Logs: rebuild the archive from the BLKCAP7 drive capture."""
import hashlib
import json
import struct
import sys
import zlib
from collections import Counter

IMG = sys.argv[1] if len(sys.argv) > 1 else "FEDRA_Blackout_Logs.img"

data = open(IMG, "rb").read()
header_len, count = struct.unpack_from("<II", data, 8)
meta = json.loads(data[16:16 + header_len])

# physical tag = permute_bits(logical) XOR mask
cal = dict(meta["calibration"])
mask = cal[0]
images = [cal[1 << i] ^ mask for i in range(16)]
assert sorted(images) == [1 << i for i in range(16)], "not a bit permutation"


def wire(logical):
    out = mask
    for i in range(16):
        if logical >> i & 1:
            out ^= images[i]
    return out


assert all(wire(a) == b for a, b in cal.items()), "calibration mismatch"
unwire = {wire(a): a for a in range(1 << 16)}

# keep only CRC-valid records
records, bad = {}, 0
for n in range(count):
    rec = data[16 + header_len + n * 1040:][:1040]
    magic, tag, gen, kind, _, size = struct.unpack_from("<4sHHBBH", rec)
    if magic != b"BSEC" or zlib.crc32(rec[:-4]) != struct.unpack_from("<I", rec, 1036)[0]:
        bad += 1
        continue
    records.setdefault((unwire[tag], gen), []).append((kind, size, rec[12:1036]))
print(f"records: {count}, rejected (bad magic/CRC): {bad}")
print("kinds:", Counter(c[0] for v in records.values() for c in v))


def fetch(logical, gen, digest):
    """Return (kind, size, body) for the copy whose full padded body matches digest."""
    for kind, size, body in records.get((logical, gen), []):
        if hashlib.sha256(body).hexdigest() == digest:
            return kind, size, body
    raise KeyError(f"no good copy of logical {logical} gen {gen}")


def parse(body):
    return json.loads(body.rstrip(b"\0"))


# walk the committed index: root -> kind 5 -> kind 4 -> kind 3
extents = []


def walk(ref):
    kind, _, body = fetch(*ref)
    node = parse(body)
    if kind == 3:
        extents.extend(node if isinstance(node, list) else [node])
        return
    for child in (node if isinstance(node, list) else [node]):
        walk(child)


for root in meta["root"]:
    walk(root)
print("extent records:", len(extents))
if "--show" in sys.argv:
    print(json.dumps(extents[:2], indent=1))

# rebuild each extent: one data lane is missing, XOR parity restores it
import itertools

stream = bytearray()
repaired = Counter()
for ext in sorted(extents, key=lambda e: e["extent"]):
    gen = ext["generation"]
    lanes = [list({b for k, _, b in records.get((a, gen), []) if k == 1}) for a in ext["lanes"]]
    parity = list({b for k, _, b in records.get((ext["parity"], gen), []) if k == 2})
    missing = [i for i, c in enumerate(lanes) if not c]
    repaired[len(missing)] += 1
    if missing:
        lanes[missing[0]] = [None]
    for combo in itertools.product(parity, *lanes):
        p, five = combo[0], list(combo[1:])
        if missing:
            x = int.from_bytes(p, "little")
            for b in five:
                if b is not None:
                    x ^= int.from_bytes(b, "little")
            five[missing[0]] = x.to_bytes(1024, "little")
        if hashlib.sha256(b"".join(five)).hexdigest() == ext["digest"]:
            stream += b"".join(five)
            break
    else:
        raise SystemExit(f"extent {ext['extent']} cannot be verified (missing lanes {missing})")

print("lanes missing per extent:", dict(repaired))
archive = zlib.decompress(bytes(stream[:meta["compressed_length"]]))
print("archive bytes:", len(archive), "sha256 ok:", hashlib.sha256(archive).hexdigest() == meta["archive_sha256"])
open("archive.bin", "wb").write(archive)
print("head:", archive[:64])
