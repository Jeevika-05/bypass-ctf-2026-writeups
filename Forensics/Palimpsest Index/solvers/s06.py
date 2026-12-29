"""Solvers for record 6 puzzle types."""
import itertools
import json
import struct
import zlib


def read_bmp(blob):
    """24-bit BMP -> pixel(x, y) returning (b, g, r), y counted from the top."""
    off = struct.unpack("<I", blob[10:14])[0]
    w, h = struct.unpack("<ii", blob[18:26])
    assert struct.unpack("<H", blob[28:30])[0] == 24
    top_down, h = h < 0, abs(h)
    stride = (w * 3 + 3) & ~3

    def pixel(x, y):
        row = y if top_down else h - 1 - y
        o = off + row * stride + x * 3
        return blob[o:o + 3]

    return pixel, w, h


def glass_orchard(header, files):
    card = json.loads(files["plate-card.json"])
    colors = [bytes(c) for c in card["fiducial_bgr"]]
    frames = []
    for plate in range(4):
        ref, w, h = read_bmp(files["plate-%d-reference.bmp" % plate])
        exp = read_bmp(files["plate-%d-exposed.bmp" % plate])[0]
        where = [[], [], []]
        for y in range(h):
            for x in range(w):
                p = ref(x, y)
                if p in colors:
                    where[colors.index(p)].append((x, y))
        found = set()
        for o, a, b in itertools.product(*where):
            ux, uy, vx, vy = a[0] - o[0], a[1] - o[1], b[0] - o[0], b[1] - o[1]
            if (ux and uy) or (vx and vy) or ux * vx + uy * vy or abs(ux + uy) != abs(vx + vy) or not ux + uy:
                continue
            cells = [(x, y, o[0] + x * ux + y * vx, o[1] + x * uy + y * vy)
                     for y in range(1, 16) for x in range(1, 16)]
            if not all(0 <= px < w and 0 <= py < h for _, _, px, py in cells):
                continue
            for c in range(3):
                bits = [(ref(px, py)[(x + 2 * y + c) % 3] ^ exp(px, py)[(x + 2 * y + c) % 3]) & 1
                        for x, y, px, py in cells[:card["frame_bytes"] * 8]]
                frame = bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))
                if frame[1] == 20 and zlib.crc32(frame[:22]) == int.from_bytes(frame[22:26], "big"):
                    found.add(frame)
        assert len(found) == 1, (plate, found)
        frames.append(found.pop())
    messages = set()
    for trio in itertools.permutations(frames, 3):
        if [f[0] for f in trio] == [0, 1, 2]:
            text = b"".join(f[2:22] for f in trio)
            if zlib.crc32(text) == card["combined_crc32"]:
                messages.add(text.decode())
    assert len(messages) == 1, messages
    return messages.pop()


def broken_telegraph(header, files):
    d = json.loads(files["telegraph.json"])
    bits = d["transmitted_bits"]
    n, lanes = len(bits), d["lanes"]
    known = {k: v for k, v in d["partial_lengths"].items() if v is not None}
    missing = sorted(k for k, v in d["partial_lengths"].items() if v is None)
    books = []
    for lengths in set(itertools.permutations(d["erased_length_multiset"])):
        table = dict(known, **dict(zip(missing, lengths)))
        code, last, book = 0, 0, {}
        for length, ch in sorted((v, k) for k, v in table.items()):
            code <<= length - last
            if code >> length:
                break
            book[format(code, "0%db" % length)] = ch
            code += 1
            last = length
        else:
            books.append((lengths, book))
    bursts = [[(s, l) for l in d["burst_lengths"] for s in range(a, b - l + 1)] for a, b in d["burst_windows"]]
    order = [i for lane in range(lanes) for i in range(lane, n, lanes)]  # transmitted index -> raw index
    found = []
    for first, second in itertools.product(*bursts):
        fixed = [int(c) for c in bits]
        for s, l in (first, second):
            for i in range(s, s + l):
                fixed[i] ^= 1
        raw = [""] * n
        for sent, original in enumerate(order):
            raw[original] = "1" if fixed[sent] else "0"
        for lengths, book in books:
            text, cur = [], ""
            for bit in raw:
                cur += bit
                if cur in book:
                    text.append(book[cur])
                    cur = ""
                elif len(cur) > 15:
                    break
            if not cur and len(text) == d["plaintext_length"]:
                plain = "".join(text)
                if zlib.crc32(plain.encode()) == d["crc32"]:
                    found.append("%s|%d:%d,%d:%d|%s" % (
                        plain, *first, *second,
                        ",".join("%s:%d" % p for p in zip(missing, lengths))))
    assert len(found) == 1, found
    return found[0]


SOLVERS = {"Glass Orchard: False Plates": glass_orchard, "Broken Telegraph: Lost Codebook": broken_telegraph}
