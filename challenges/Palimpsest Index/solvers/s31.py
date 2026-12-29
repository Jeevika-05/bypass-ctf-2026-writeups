"""Solvers for record 31 puzzle types (needs numpy)."""
import collections
import hashlib
import itertools
import json
import random
import struct
import zlib

import numpy as np


def meridian_ash(header, files):
    control = json.loads(files["control-points.json"])
    surveys = json.loads(files["surveys.json"])
    orientations = [np.eye(2, dtype=int)[list(p)] * np.array(s)
                    for p in itertools.permutations(range(2)) for s in itertools.product((1, -1), repeat=2)]
    frames, bad_ties = {}, []
    for name in sorted({t["frame"] for t in control["ties"]}):
        ties = [t for t in control["ties"] if t["frame"] == name]
        options = []
        for scale in control["scales"]:
            for matrix in orientations:
                votes = collections.Counter(tuple(np.array(t["global"]) - scale * matrix.dot(t["local"])) for t in ties)
                offset, count = votes.most_common(1)[0]
                options.append((count, len(options), scale, matrix, np.array(offset)))
        options.sort(key=lambda o: -o[0])
        count, _, scale, matrix, offset = options[0]
        assert count == control["valid_per_frame"] and options[1][0] < count, (name, count, options[1][0])
        frames[name] = (scale, matrix, offset)
        bad_ties += [t["id"] for t in ties if any(scale * matrix.dot(t["local"]) + offset != np.array(t["global"]))]
    stations = []
    for s in surveys["stations"]:
        scale, matrix, offset = frames[s["frame"]]
        stations.append((s["id"], scale * matrix.dot(s["local"]) + offset,
                         s.get("square_range", s.get("squared_range"))))
    rng = random.Random(1)
    found = {}
    for _ in range(3000):
        (_, p0, r0), *others = rng.sample(stations, 3)
        matrix = np.array([2 * (p - p0) for _, p, _ in others], float)
        rhs = np.array([r0 - r + p.dot(p) - p0.dot(p0) for _, p, r in others], float)
        if abs(np.linalg.det(matrix)) < 1:
            continue
        beacon = np.rint(np.linalg.solve(matrix, rhs)).astype(int)
        good = [(beacon - p).dot(beacon - p) == r for _, p, r in stations]
        if sum(good) == 19 and all(-2048 <= v <= 2048 for v in beacon):
            found[tuple(beacon)] = sorted(s[0] for s, ok in zip(stations, good) if not ok)
    assert len(found) == 1, list(found)
    beacon, bad = next(iter(found.items()))
    return "%d,%d|%s|%s" % (*beacon, ",".join(sorted(bad_ties)), ",".join(bad))


def textile_codec(header, files):
    card = json.loads(files["archive-card.json"])
    cal = json.loads(files["codec-calibration.json"])
    table = [None] * len(cal["witnesses"])
    for w in cal["witnesses"]:
        table[w["index"]] = collections.Counter(w["observations"]).most_common(1)[0][0]
    assert sorted(table) == sorted(cal["possible_characters"])
    blocks = {}  # crc -> (parent tag, plaintext)
    for name, blob in files.items():
        if not name.endswith(".dat") or len(blob) < 7 or (len(blob) - 7) % 2:
            continue
        crc, size, parent = struct.unpack(">IHB", blob[:7])
        runs = blob[7:]
        if any(c == 0 for c in runs[::2]) or sum(runs[::2]) != size or any(i >= len(table) for i in runs[1::2]):
            continue
        order, last = list(table), []
        for count, index in zip(runs[::2], runs[1::2]):
            for _ in range(count):
                ch = order.pop(index)
                order.insert(0, ch)
                last.append(ch)
        # inverse BWT: follow the stable sort permutation from every possible primary row
        links = sorted(range(size), key=lambda i: (last[i], i))
        for primary in range(size):
            row, out = primary, bytearray()
            for _ in range(size):
                row = links[row]
                out.append(last[row])
            if zlib.crc32(bytes(out)) == crc:
                blocks[crc] = (parent, bytes(out))
                break
    found = set()

    def walk(position, crc, tail):
        parent, plain = blocks[crc]
        if plain[:3] != b"%02d|" % position:
            return
        chain = [plain] + tail
        if position == 0:
            if parent == 0:
                for data in (b"".join(p[3:] for p in chain), b"".join(chain)):
                    if hashlib.sha256(data).hexdigest() == card["archive_sha256"]:
                        found.add(b"".join(p[3:] for p in chain).decode())
            return
        for previous in blocks:
            if previous & 255 == parent:
                walk(position - 1, previous, chain)

    walk(card["parts"] - 1, card["terminal_crc32"], [])
    assert len(found) == 1, (len(found), len(blocks))
    return found.pop()


SOLVERS = {"Meridian Ash: Broken Datum": meridian_ash, "Textile Codec": textile_codec}
