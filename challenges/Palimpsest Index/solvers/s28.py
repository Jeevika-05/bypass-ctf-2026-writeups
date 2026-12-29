"""Solvers for record 28 puzzle types."""
import hashlib
import json
import struct
import zlib


def interference_spectrum(header, files):
    d = json.loads(files["spectrum-graph.json"])
    costs = d.get("costs") or d.get("assignment_costs") or d["vertex_costs"]
    n = len(costs)
    adjacent = [[] for _ in range(n)]
    for u, v in d["edges"]:
        adjacent[max(u, v)].append(min(u, v))
    rest = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        rest[i] = rest[i + 1] + min(costs[i])
    best = [float("inf"), None]

    def search(channels, total):
        i = len(channels)
        if total + rest[i] >= best[0]:
            return
        if i == n:
            best[:] = [total, list(channels)]
            return
        for c in range(4):
            if all(channels[j] != c for j in adjacent[i]):
                channels.append(c)
                search(channels, total + costs[i][c])
                channels.pop()

    search([], 0)
    return "%d|%s" % (best[0], "".join(map(str, best[1])))


def echo_blocks(blob):
    """Every (ordinal, parent_tag, crc, plaintext) reading of a fragment under either revision."""
    for revision in "AB":
        if revision == "A":
            parent, ordinal, size, crc = struct.unpack("<BBHI", blob[:8])
        else:
            crc, ordinal, parent, size = struct.unpack(">IBBH", blob[:8])
        if size != len(blob) - 8 or size % 2:
            continue
        key = (parent ^ ordinal * 29) & 255
        stored = bytes(c ^ key for c in blob[8:])
        first, second = stored[0::2], stored[1::2]
        counts, values = (first, second) if revision == "A" else (second, first)
        if 0 in counts:
            continue
        deltas = b"".join(bytes([v]) * c for c, v in zip(counts, values))
        last, plain = 0, bytearray()
        for x in deltas:
            last ^= x
            plain.append(last)
        if zlib.crc32(bytes(plain)) == crc:
            yield ordinal, parent, crc, bytes(plain)


def archive_of_echoes(header, files):
    card = json.loads(files["directory-card.json"])
    blocks = set()
    for name, blob in files.items():
        if name.startswith("fragments/"):
            blocks.update(echo_blocks(blob))
    found = set()

    def walk(position, crc, tail):
        for ordinal, parent, block_crc, plain in blocks:
            if block_crc != crc or ordinal != position % 8:
                continue
            if position == 0:
                data = plain + tail
                if parent == 0 and hashlib.sha256(data).hexdigest() == card["archive_sha256"]:
                    found.add(data)
                continue
            for previous in {b[2] for b in blocks if b[0] == (position - 1) % 8 and b[2] & 255 == parent}:
                walk(position - 1, previous, plain + tail)

    walk(card["blocks"] - 1, card["terminal_crc32"], b"")
    assert len(found) == 1, len(found)
    return found.pop().decode("ascii")


SOLVERS = {"Interference Spectrum": interference_spectrum, "Archive of Echoes: Broken Directory": archive_of_echoes}
