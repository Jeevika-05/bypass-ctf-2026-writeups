"""Solvers for record 26 puzzle types."""
import hashlib
import json
import struct
import zlib


def sequence_alignment(header, files):
    d = json.loads(files["alignment.json"])
    a, b = d["first"], d["second"]
    sub = d.get("substitution") or d["substitution_costs"]
    dele = d.get("deletion") or d["deletion_costs"]
    ins = d.get("insertion") or d["insertion_costs"]
    n, m = len(a), len(b)

    def moves(i, j, table):
        if i < n:
            yield dele[a[i]] + table[i + 1][j], "D", i + 1, j
        if j < m:
            yield ins[b[j]] + table[i][j + 1], "I", i, j + 1
        if i < n and j < m:
            yield sub[a[i]][b[j]] + table[i + 1][j + 1], "M", i + 1, j + 1

    togo = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n, -1, -1):
        for j in range(m, -1, -1):
            if i < n or j < m:
                togo[i][j] = min(c for c, *_ in moves(i, j, togo))
    i = j = 0
    ops = []
    while i < n or j < m:
        _, op, i, j = min(moves(i, j, togo))
        ops.append(op)
    return "%d|%s" % (togo[0][0], "".join(ops))


def differential_stream(header, files):
    card = json.loads(next(v for k, v in files.items() if k.endswith(".json")))
    frames = {}
    for name, blob in files.items():
        if not name.endswith(".dat") or len(blob) < 12:
            continue
        seq, parent, size, crc = struct.unpack(">HIHI", blob[:12])
        if len(blob) != 12 + size:
            continue
        key, last, plain = (parent ^ seq * 41) & 255, 0, bytearray()
        for c in blob[12:]:
            last = c ^ last ^ key
            plain.append(last)
        if zlib.crc32(bytes(plain)) == crc:
            frames[seq, parent] = (bytes(plain), crc)
    data, parent, seq = b"", 0, 0
    while (seq, parent) in frames:
        plain, parent = frames[seq, parent]
        data += plain
        seq += 1
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"], (seq, len(data))
    return data[256:304].decode("ascii")


SOLVERS = {"Sequence Alignment": sequence_alignment, "Differential Stream": differential_stream}
