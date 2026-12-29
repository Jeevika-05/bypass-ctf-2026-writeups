"""Solvers for record 17 puzzle types."""
import itertools
import json
import struct


def rotated_bit_bus(header, files):
    d = json.loads(files["observations.json"])
    mapping = []
    for out in range(32):
        scores = sorted(((sum(((a >> src) & 1) ^ pol == (b >> out) & 1 for a, b in d["probes"]), src, pol)
                         for src in range(32) for pol in (0, 1)), reverse=True)
        assert scores[0][0] > scores[1][0], out
        mapping.append(scores[0][1:])
    assert sorted(s for s, _ in mapping) == list(range(32))
    plain = [sum((((v >> out) & 1) ^ pol) << src for out, (src, pol) in enumerate(mapping)) for v in d["target"]]
    return struct.pack("<%dI" % len(plain), *plain).decode("ascii").rstrip("\0")


def twofold_inventory(header, files):
    d = json.loads(files["inventory.json"])
    by_class = [[i for i in d["items"] if i["class"] == c] for c in range(len(d["class_counts"]))]
    choices = [list(itertools.combinations(items, k)) for items, k in zip(by_class, d["class_counts"])]

    def combine(groups):
        for pick in itertools.product(*groups):
            items = [i for group in pick for i in group]
            yield sum(i["mass"] for i in items), sum(i["flux"] for i in items), [i["id"] for i in items]

    left = {}
    for mass, flux, ids in combine(choices[:3]):
        left.setdefault((mass, flux), []).append(ids)
    found = [a + ids for mass, flux, ids in combine(choices[3:])
             for a in left.get((d["total_mass"] - mass, d["total_flux"] - flux), [])]
    assert len(found) == 1, len(found)
    return ",".join(sorted(found[0]))


SOLVERS = {"Rotated Bit Bus": rotated_bit_bus, "Twofold Inventory": twofold_inventory}
