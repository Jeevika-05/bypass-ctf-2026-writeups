"""Solvers for record 35 puzzle types."""
import json
import random

from s30 import solve_square
from s13 import solve_mod


def prism_matrix(header, files):
    cal = json.loads(files["calibration.json"])
    cap = json.loads(files["capture.json"])
    p, n = cal["modulus"], 6
    perm = []  # exported[k] = canonical[perm[k]]
    for k in range(n):
        votes = [sum(lab["exported"][k] == lab["canonical"][i] for lab in cal["channel_labels"]) for i in range(n)]
        assert max(votes) >= len(cal["channel_labels"]) - cal["label_faults"]
        perm.append(votes.index(max(votes)))
    assert sorted(perm) == list(range(n))

    def canonical(block):
        out = [0] * n
        for k in range(n):
            out[perm[k]] = block[k]
        return out

    samples = [(s["id"], s["stimulus"], canonical(s["exported"])) for s in cal["samples"]]
    rng = random.Random(1)
    model = []
    for j in range(n):
        rows = [x + [1, y[j]] for _, x, y in samples]
        for _ in range(20000):
            sol = solve_square(rng.sample(rows, n + 3), p)
            if sol and sum((sum(c * v for c, v in zip(sol, r[:-1])) - r[-1]) % p == 0 for r in rows) >= len(rows) - cal["sample_faults"]:
                break
        else:
            raise ValueError("channel %d" % j)
        model.append(sol)
    damaged = sorted(i for i, x, y in samples
                     if any((sum(c * v for c, v in zip(model[j], x + [1])) - y[j]) % p for j in range(n)))
    assert len(damaged) == cal["sample_faults"], damaged
    previous, plain = cap["initial_feedback"], []
    for block in cap["blocks"]:
        y = canonical(block)
        x = solve_mod([model[j][:n] + [(y[j] - model[j][n]) % p] for j in range(n)], p)
        plain += [(a - b) % p for a, b in zip(x, previous)]
        previous = y
    return "".join(cap["alphabet"][v] for v in plain) + "|" + ",".join(damaged)


def adjacent_powers(header, files):
    d = json.loads(files["observations.json"])
    image = {a: b for _, a, b in d["probes"]}
    preimage = {b: a for a, b in image.items()}
    assert len(preimage) == 43
    return ",".join(str(preimage[t]) for t in d["target"])


SOLVERS = {"Prism Matrix": prism_matrix, "Adjacent Powers": adjacent_powers}
