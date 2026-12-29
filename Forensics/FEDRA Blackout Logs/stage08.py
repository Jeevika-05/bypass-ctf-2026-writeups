# Stage 8: anchored constant-acceleration track and XOR stripes
import glob, hashlib, itertools, json, struct, zlib

j = json.load(open("stage08/r0/tracks.json"))
x0, y0 = j["anchored_position"]
frames = sorted(j["frames"], key=lambda f: f["tick"])
seen = [(f["tick"], {tuple(p) for p in f["points"]}) for f in frames]
V = range(j["velocity_bounds"][0], j["velocity_bounds"][1] + 1)
A = range(j["acceleration_bounds"][0], j["acceleration_bounds"][1] + 1)
hits = []
for vx, vy, ax, ay in itertools.product(V, V, A, A):
    path = []
    for t, points in seen:
        p = (x0 + vx * t + ax * t * (t - 1) // 2, y0 + vy * t + ay * t * (t - 1) // 2)
        if p not in points:
            break
        path.append(p)
    else:
        hits.append(((vx, vy, ax, ay), path))
assert len(hits) == 1, len(hits)
(vx, vy, ax, ay), path = hits[0]
ans0 = f"{x0},{y0},{vx},{vy},{ax},{ay}|" + ";".join(f"{x},{y}" for x, y in path)

card = json.load(open("stage08/r1/card.json"))
B, K = card["block_bytes"], card["data_lanes"]
stripes = {}
for f in glob.glob("stage08/r1/*.bin"):
    raw = open(f, "rb").read()
    if zlib.crc32(raw[:-4]) == int.from_bytes(raw[-4:], "big"):
        s, lane = struct.unpack_from(">HB", raw)
        stripes.setdefault(s, {})[lane] = raw[3:3 + B]
data = bytearray()
for s in sorted(stripes):
    lanes = stripes[s]
    missing = [i for i in range(K + 1) if i not in lanes]
    assert len(missing) <= 1
    if missing:
        x = 0
        for b in lanes.values():
            x ^= int.from_bytes(b, "big")
        lanes[missing[0]] = x.to_bytes(B, "big")
    data += b"".join(lanes[i] for i in range(K))
data = bytes(data[:card["size"]])
assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
ans1 = data[256:304].decode()

print(ans0, ans1, sep="\n")
open("prev_s9.txt", "w", newline="").write(ans0 + "\n" + ans1)
