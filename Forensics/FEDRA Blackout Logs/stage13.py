# Stage 13: drifting recorder clocks and the redundant XOR-delta log
import hashlib, itertools, json, zlib

j = json.load(open("stage13/r0/clock-register.json"))
(blo, bhi), (plo, phi) = j["bias_bounds"], j["step_period_bounds"]
devices = sorted({c["device"] for c in j["calibration"]})
params = {}
for d in devices:
    cal = [(c["reference"], c["raw"]) for c in j["calibration"] if c["device"] == d]
    need = len(cal) - j["bad_per_device"]
    fits = []
    for g in j["gain_options"]:
        for p in range(plo, phi + 1):
            for b in range(blo, bhi + 1):
                if sum(g * t + b + t // p == r for t, r in cal) >= need:
                    fits.append((g, b, p))
    assert len(fits) == 1, (d, fits)
    params[d] = fits[0]


def physical(e):
    g, b, p = params[e["device"]]
    guess = int((e["raw"] - b) / (g + 1 / p))
    (t,) = [t for t in range(guess - 5, guess + 6) if g * t + b + t // p == e["raw"]]
    return t


times = {e["id"]: physical(e) for e in j["events"]}
assert len(set(times.values())) == len(times)
ans0 = (",".join(sorted(times, key=times.get)) + "|"
        + ";".join(f"{d}:{g},{b},{p}" for d, (g, b, p) in params.items()))
print(ans0)

j = json.load(open("stage13/r1/observations.json"))
groups = {}
for seq, key, prev, stored, crc in j["rows"]:
    groups.setdefault(seq, []).append((key, prev, stored, crc))


def decode(key, prev, stored):
    out = bytearray()
    for s in stored:
        prev = s ^ prev ^ key
        out.append(prev)
    return bytes(out)


text = bytearray()
for seq in sorted(groups):
    reps = groups[seq]
    (head,) = {(k, p, c) for k, p, _, c in reps}
    key, prev, crc = head
    columns = [sorted({r[2][i] for r in reps}) for i in range(8)]
    found = {decode(key, prev, s) for s in itertools.product(*columns) if zlib.crc32(decode(key, prev, s)) == crc}
    assert len(found) == 1, (seq, found)
    text += found.pop()
assert hashlib.sha256(text).hexdigest() == j["answer_sha256"]
ans1 = text.decode()
print(ans1)
open("prev_s14.txt", "w", newline="").write(ans0 + "\n" + ans1)
