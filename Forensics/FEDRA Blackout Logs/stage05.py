# Stage 5: permuted base32 and the four-bit PPM film
import base64, hashlib, json, zlib

card = json.load(open("stage05/r0/card.json"))
table = {}
for ex in card["examples"]:
    std = base64.b32encode(bytes.fromhex(ex["raw"])).decode().rstrip("=")
    for a, b in zip(ex["encoded"], std):
        assert table.setdefault(a, b) == b
parts = {}
for r in json.load(open("stage05/r0/records.json")):
    if zlib.crc32(r["content"].encode()) == r["crc32"]:
        parts[r["order"]] = r["content"]
text = "".join(table[c] for k in sorted(parts) for c in parts[k])
data = base64.b32decode(text + "=" * (-len(text) % 8))[:card["size"]]
assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
ans0 = data[256:304].decode()

card = json.load(open("stage05/r1/card.json"))
ppm = open("stage05/r1/film.ppm", "rb").read()
w, h = card["width"], card["height"]
pix = ppm[-3 * w * h:]
near = {s: c["nibble"] for c in card["calibration"] for s in c["samples"]}
nib = []
for y in range(h):
    row = [near[pix[3 * (y * w + x)]] for x in range(w)]
    s = card["row_left_shifts"][y]
    nib += [row[(x - s) % w] for x in range(w)]
data = bytes(nib[i] << 4 | nib[i + 1] for i in range(0, len(nib) - 1, 2))[:card["size"]]
assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
ans1 = data[256:304].decode()

print(ans0, ans1, sep="\n")
open("prev_s6.txt", "w", newline="").write(ans0 + "\n" + ans1)
