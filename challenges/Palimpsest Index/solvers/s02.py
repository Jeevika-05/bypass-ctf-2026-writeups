"""Solvers for record 2 puzzle types."""
import json


def state_bus(header, files):
    d = json.loads(files["observations.json"])
    table = {(s, o): (i, n) for s, i, o, n in d["probes"]}
    state, out = 0, []
    for o in d["target"]:
        i, state = table[state, o]
        out.append(str(i))
    return "".join(out)


def serpentine_film(header, files):
    d = json.loads(files["observations.json"])
    image = []
    for y, pixels, masked in sorted(d["rows"]):
        row = [p ^ (masked ^ 17) for p in pixels]
        image += row[::-1] if y % 2 else row
    return "".join(d["alphabet"][image[i]] for i in d["indices"])


SOLVERS = {"State Bus": state_bus, "Serpentine Film": serpentine_film}
