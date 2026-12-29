"""Solvers for record 21 puzzle types (needs numpy)."""
import collections
import hashlib
import json
import random

import numpy as np


def ghost_instrument(header, files):
    cal = json.loads(files["calibration.json"])
    a = json.loads(files["instrument-a.json"])
    b = json.loads(files["instrument-b.json"])
    q = cal["quantum"]
    perm = []  # B index k stores canonical index perm[k]
    for k in range(8):
        votes = [sum(p["sensor_b"][k] == p["canonical"][i] for p in cal["feature_pairs"]) for i in range(8)]
        assert max(votes) >= len(cal["feature_pairs"]) - cal["feature_pair_faults"]
        perm.append(votes.index(max(votes)))
    assert sorted(perm) == list(range(8))
    lo, hi = cal["bias_bounds"]
    gains = [(g, s) for g in cal["gain_options"] for s in range(lo, hi + 1)
             if sum((g * r["level"] + s) // q * q == r["reading"] for r in cal["gain_calibration"])
             >= len(cal["gain_calibration"]) - cal["gain_faults"]]

    xa = np.array([[1] + r["features"] for r in a["rows"]])
    ya = np.array([r["reading"] for r in a["rows"]])
    xb = np.array([[1] + [0] * 8 for _ in b["rows"]])
    for n, r in enumerate(b["rows"]):
        for k in range(8):
            xb[n, 1 + perm[k]] = r["features"][k]
    yb = np.array([r["reading"] for r in b["rows"]])
    want_a, want_b = len(ya) - a["bad_count"], len(yb) - b["bad_count"]
    rng = random.Random(1)
    tried, found = set(), {}
    for _ in range(100000):
        pick = rng.sample(range(len(ya)), 9)
        try:
            c = np.linalg.solve(xa[pick], ya[pick])
        except np.linalg.LinAlgError:
            continue
        r = np.rint(c).astype(int)
        if np.abs(c - r).max() > 1e-6 or np.abs(r).max() > 27 or tuple(r) in tried:
            continue
        tried.add(tuple(r))
        good_a = xa @ r == ya
        if good_a.sum() != want_a:
            continue
        for g, s in gains:
            good_b = (g * (xb @ r) + s) // q * q == yb
            if good_b.sum() == want_b:
                rejected = [row["id"] for row, ok in zip(a["rows"], good_a) if not ok]
                rejected += [row["id"] for row, ok in zip(b["rows"], good_b) if not ok]
                found[tuple(r), g, s] = sorted(rejected)
    assert len(found) == 1, list(found)
    (coeffs, gain, bias), rejected = next(iter(found.items()))
    return "%s|%s|%d,%d|%s" % (",".join(map(str, coeffs)), ",".join(map(str, perm)), gain, bias, ",".join(rejected))


def last_logbook(header, files):
    heads = json.loads(files["headers.json"])
    offsets = {}
    for medium in ("amber", "obsidian"):
        votes = collections.Counter(c["raw"] - c["trusted"] for c in heads["clock_calibration"] if c["medium"] == medium)
        offsets[medium] = votes.most_common(1)[0][0]
    halves = {}
    for medium in ("amber", "obsidian"):
        halves[medium] = [(f["raw_time"] - offsets[medium], f["fragment"])
                          for f in json.loads(files[medium + ".json"])["fragments"]]
    valid = {}
    for h in heads["headers"]:
        near = {m: [p for t, p in halves[m] if abs(t - h["time"]) <= 2] for m in halves}
        for first in near["amber"]:
            for second in near["obsidian"]:
                text = "%s|%d|%d|%s|%s" % (h["id"], h["sequence"], h["time"], first + second, h["parent"])
                if hashlib.sha256(text.encode()).hexdigest() == h["digest"]:
                    valid[h["digest"]] = (h, first + second)
    chain, digest = [], heads["terminal"]
    for sequence in range(heads["records"] - 1, -1, -1):
        h, payload = valid[digest]
        assert h["sequence"] == sequence
        chain.append((h["id"], payload))
        digest = h["parent"]
    assert digest == heads["genesis"]
    chain.reverse()
    return ",".join(i for i, _ in chain) + "|" + hashlib.sha256("".join(p for _, p in chain).encode()).hexdigest()


SOLVERS = {"Ghost Instrument: Coupled Sensors": ghost_instrument, "Last Logbook: Anonymous Media": last_logbook}
