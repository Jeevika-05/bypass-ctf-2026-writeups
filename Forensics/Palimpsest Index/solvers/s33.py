"""Solvers for record 33 puzzle types."""
import collections
import hashlib
import itertools
import json


def residue_chronicle(header, files):
    cap = json.loads(files["captures.json"])
    cal = json.loads(files["channel-calibration.json"])
    models = {}
    for ch in cal["channels"]:
        p, vectors = ch["modulus"], ch["test_vectors"]
        for (x1, y1), (x2, y2) in itertools.combinations(vectors, 2):
            if (x1 - x2) % p == 0:
                continue
            gain = (y1 - y2) * pow(x1 - x2, -1, p) % p
            bias = (y1 - gain * x1) % p
            if gain and sum((gain * x + bias - y) % p == 0 for x, y in vectors) >= len(vectors) - cal["faults_per_channel"]:
                models[ch["channel"]] = (p, gain, bias)
                break
    residues = []
    for r in cap["records"]:
        p, gain, bias = models[r["channel"]]
        residues.append((r["channel"], p, (r["captured"] - bias) * pow(gain, -1, p) % p))
    for excluded in itertools.combinations(range(len(residues)), cap["faults"]):
        value, modulus = 0, 1
        for i, (_, p, r) in enumerate(residues):
            if i in excluded:
                continue
            value += modulus * ((r - value) * pow(modulus, -1, p) % p)
            modulus *= p
        if value < 2 ** cap["bit_limit"] and hashlib.sha256(value.to_bytes(19, "big")).hexdigest() == cap["sha256"]:
            return "%d|%s" % (value, ",".join(sorted(residues[i][0] for i in excluded)))
    raise ValueError("no subset")


def drift_register(header, files):
    d = json.loads(files["clock-register.json"])
    low, high = d["bias_bounds"]
    period_low, period_high = d["step_period_bounds"]
    samples = collections.defaultdict(list)
    for s in d["calibration"]:
        samples[s["device"]].append((s["reference"], s["raw"]))
    models = {}
    for device, points in samples.items():
        found = []
        for gain in d["gain_options"]:
            for period in range(period_low, period_high + 1):
                bias, votes = collections.Counter(raw - gain * t - t // period for t, raw in points).most_common(1)[0]
                if low <= bias <= high and votes >= len(points) - d["bad_per_device"]:
                    found.append((gain, bias, period))
        assert len(found) == 1, (device, found)
        models[device] = found[0]
    timed = []
    for e in d["events"]:
        gain, bias, period = models[e["device"]]
        lo, hi = -10 ** 7, 10 ** 7
        while lo < hi:
            mid = (lo + hi) // 2
            if gain * mid + bias + mid // period < e["raw"]:
                lo = mid + 1
            else:
                hi = mid
        assert gain * lo + bias + lo // period == e["raw"], e
        timed.append((lo, e["id"]))
    return "%s|%s" % (",".join(i for _, i in sorted(timed)),
                      ";".join("%s:%d,%d,%d" % (k, *models[k]) for k in sorted(models)))


SOLVERS = {"Residue Chronicle": residue_chronicle, "Drift Register": drift_register}
