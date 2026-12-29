"""Note 16: single-parity (RAID-style) reconstruction of one lost lane per stripe."""
import base64, hashlib, zlib


def solve(page):
    ev = {e["name"]: e for e in page["evidence"]}
    card = ev["card.json"]["json"]
    lanes, size = card["data_lanes"], card["block_bytes"]
    stripes = {}
    for name, e in ev.items():
        if name.startswith("shards/"):
            blob = base64.b64decode(e["base64"])
            assert len(blob) == size + 7 and zlib.crc32(blob[:-4]) == int.from_bytes(blob[-4:], "big")
            stripes.setdefault(int.from_bytes(blob[:2], "big"), {})[blob[2]] = blob[3:-4]
    stream = b""
    for number in range(card["stripes"]):
        have = stripes[number]
        missing = [i for i in range(lanes + 1) if i not in have]
        assert len(missing) == 1
        rebuilt = bytearray(size)
        for block in have.values():
            rebuilt = bytearray(a ^ b for a, b in zip(rebuilt, block))
        have[missing[0]] = bytes(rebuilt)
        stream += b"".join(have[i] for i in range(lanes))
    data = stream[:card["size"]]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")
