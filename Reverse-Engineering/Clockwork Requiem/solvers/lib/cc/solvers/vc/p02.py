"""Note 2: rebuild a block chain from anonymous fragments in two header revisions."""
import base64, hashlib, struct, zlib


def decode(blob):
    """Every CRC-valid reading of one fragment as (ordinal, parent_tag, crc, plaintext)."""
    out = []
    for rev in "AB":
        if rev == "A":
            parent, ordinal, length, crc = struct.unpack("<BBHI", blob[:8])
        else:
            crc, ordinal, parent, length = struct.unpack(">IBBH", blob[:8])
        payload = blob[8:]
        if length != len(payload) or length % 2:
            continue
        key = (parent ^ (ordinal * 29)) & 255
        payload = bytes(b ^ key for b in payload)
        runs = bytearray()
        for i in range(0, len(payload), 2):
            a, b = payload[i], payload[i + 1]
            count, value = (a, b) if rev == "A" else (b, a)
            if not count:
                break
            runs += bytes([value]) * count
        else:
            plain, prev = bytearray(), 0
            for d in runs:
                prev ^= d
                plain.append(prev)
            if zlib.crc32(plain) == crc:
                out.append((ordinal, parent, crc, bytes(plain)))
    return out


def solve(page):
    ev = {e["name"]: e for e in page["evidence"]}
    card = ev["directory-card.json"]["json"]
    index = {}
    for name, e in ev.items():
        if name.startswith("fragments/"):
            for ordinal, parent, crc, plain in decode(base64.b64decode(e["base64"])):
                index.setdefault((ordinal, parent), {})[plain] = crc
    total = card["blocks"]
    found = []

    def walk(i, parent, chain, last):
        if i == total:
            if last == card["terminal_crc32"]:
                data = b"".join(chain)
                if hashlib.sha256(data).hexdigest() == card["archive_sha256"]:
                    found.append(data)
            return
        for plain, crc in index.get((i % 8, parent), {}).items():
            if not found:
                walk(i + 1, crc & 255, chain + [plain], crc)

    walk(0, 0, [], None)
    return found[0].decode("utf-8")
