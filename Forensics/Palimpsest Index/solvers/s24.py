"""Solvers for record 24 puzzle types."""
import hashlib
import itertools
import json
import zlib

from s08 import read_ppm


def calibration_film(header, files):
    d = json.loads(files["card.json"])
    prototypes = [(c["nibble"], sorted(c["samples"])[1]) for c in d["calibration"]]
    image = read_ppm(files["film.ppm"])
    symbols = []
    for row, shift in zip(image, d["row_left_shifts"]):
        values = [min(prototypes, key=lambda p: abs(p[1] - px[0]))[0] for px in row]
        width = len(values)
        symbols += [values[(i - shift) % width] for i in range(width)]
    data = bytes(symbols[i] << 4 | symbols[i + 1] for i in range(0, len(symbols), 2))[: d["size"]]
    assert hashlib.sha256(data).hexdigest() == d["archive_sha256"]
    return data[256:304].decode("ascii")


def causal_order(header, files):
    d = json.loads(files["chronology.json"])
    total = len(d["events"])
    before = d["precedence"]
    options = []
    for g in d["groups"]:
        ranked = sorted(g["members"])
        found = [p for p in itertools.permutations(range(total), 4)
                 if sum(p) == g["slot_sum"] and sum((r + 1) * v for r, v in enumerate(p)) == g["weighted"]]
        placements = [dict(zip(ranked, p)) for p in found]
        options.append([pl for pl in placements
                        if all(pl[a] < pl[b] for a, b in before if a in pl and b in pl)])
    solutions = []

    def search(placed, used, pending):
        if not pending:
            order = [e for e, _ in sorted(placed.items(), key=lambda kv: kv[1])]
            text = ",".join(order)
            if zlib.crc32(text.encode()) == d["order_crc32"]:
                solutions.append(text)
            return
        group, rest = None, None
        for k in pending:
            fit = [pl for pl in options[k] if not used.intersection(pl.values())
                   and all((a not in pl or b not in placed or pl[a] < placed[b])
                           and (b not in pl or a not in placed or placed[a] < pl[b]) for a, b in before)]
            if rest is None or len(fit) < len(rest):
                group, rest = k, fit
        for pl in rest:
            search({**placed, **pl}, used | set(pl.values()), [k for k in pending if k != group])

    search({}, set(), list(range(len(options))))
    assert len(set(solutions)) == 1, len(solutions)
    return solutions[0]


SOLVERS = {"Calibration Film": calibration_film, "Causal Order": causal_order}
