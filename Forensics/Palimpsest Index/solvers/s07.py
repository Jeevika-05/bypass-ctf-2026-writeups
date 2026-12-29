"""Solvers for record 7 puzzle types."""
import functools
import hashlib
import json
import struct


def transposed_bitplanes(header, files):
    d = json.loads(files["card.json"])
    planes = []
    for k in range(d["planes"]):
        blob, bits = files["planes/%d.rle" % k], []
        for bit, count in struct.iter_unpack("<BI", blob):
            bits += [bit] * count
        assert len(bits) == d["size"]
        planes.append(bits)
    exported = [sum(planes[k][i] << k for k in range(len(planes))) for i in range(d["size"])]
    mapping = []  # for each exported bit: (source bit, polarity)
    for out in range(8):
        scores = sorted(
            ((sum(((a >> src) & 1) ^ pol == (b >> out) & 1 for a, b in d["samples"]), src, pol)
             for src in range(8) for pol in (0, 1)), reverse=True)
        mapping.append(scores[0][1:])
    assert sorted(s for s, _ in mapping) == list(range(8)), mapping
    data = bytes(sum((((v >> out) & 1) ^ pol) << src for out, (src, pol) in enumerate(mapping)) for v in exported)
    assert hashlib.sha256(data).hexdigest() == d["archive_sha256"]
    return data[256:304].decode("ascii")


def weighted_syntax(header, files):
    d = json.loads(files["parse.json"])
    words = d["terminals"]

    @functools.lru_cache(maxsize=None)
    def best(i, j, symbol):
        if j - i == 1:
            return d["leaf_costs"][symbol][words[i]], "%s(%d)" % (symbol, words[i])
        options = []
        for parent, left, right, cost in d["rules"]:
            if parent != symbol:
                continue
            for k in range(i + 1, j):
                a, b = best(i, k, left), best(k, j, right)
                options.append((cost + a[0] + b[0], "%s(%s,%s)" % (symbol, a[1], b[1])))
        return min(options) if options else (float("inf"), "")

    cost, tree = best(0, len(words), d["root"])
    return "%d|%s" % (cost, tree)


SOLVERS = {"Transposed Bitplanes": transposed_bitplanes, "Weighted Syntax": weighted_syntax}
