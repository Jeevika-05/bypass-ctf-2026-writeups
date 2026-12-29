# Stage 16: affine cipher with output feedback, and the XOR-chained frames
import glob, hashlib, json, struct, zlib

card = json.load(open("stage16/r0/card.json"))
_, a, b = max((sum((a * x + b) % 256 == y for x, y in card["calibration"]), a, b)
              for a in range(1, 256, 2) for b in range(256))
enc = open("stage16/r0/capture.bin", "rb").read()
prev, data, inv = card["initial_feedback"], bytearray(), pow(a, -1, 256)
for c in enc:
    data.append((inv * (c - b)) % 256 ^ prev)
    prev = c
data = bytes(data[:card["size"]])
assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
ans0 = data[256:304].decode()

card = json.load(open("stage16/r1/card.json"))
frames = []
for f in glob.glob("stage16/r1/*.dat"):
    raw = open(f, "rb").read()
    seq, parent, n, crc = struct.unpack_from(">HIHI", raw)
    if len(raw) != 12 + n:
        continue
    prev, plain = 0, bytearray()
    for c in raw[12:]:
        prev = c ^ prev ^ ((parent ^ seq * 41) & 255)
        plain.append(prev)
    if zlib.crc32(plain) == crc:
        frames.append((seq, parent, crc, bytes(plain)))


def walk(seq, parent, data):
    if parent == card["terminal_crc"] and hashlib.sha256(data[:card["size"]]).hexdigest() == card["archive_sha256"]:
        yield data[:card["size"]]
    for s, p, c, plain in frames:
        if s == seq and p == parent:
            yield from walk(seq + 1, c, data + plain)


data = next(d for start in (0, 1) for d in walk(start, 0, b""))
ans1 = data[256:304].decode()
print(ans0, ans1, sep="\n")
open("prev_s17.txt", "w", newline="").write(ans0 + "\n" + ans1)
