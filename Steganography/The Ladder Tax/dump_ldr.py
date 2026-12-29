import os, struct, hashlib, json
import numpy as np

PATH = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png"
OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"

with open(PATH, "rb") as f:
    raw = f.read()
pos = 8
delays = []
while pos + 8 <= len(raw):
    ln, ct = struct.unpack(">I4s", raw[pos:pos+8])
    cd = raw[pos+8:pos+8+ln]
    pos += 12 + ln
    if ct == b"fcTL":
        delays.append(struct.unpack(">IIIIIHHBB", cd)[5])

base = np.load(os.path.join(OUT, "frame_000.npy"))
b1 = base[300:300+176, 64:64+576]
g1_list = []
for i in range(1, 9):
    arr = np.load(os.path.join(OUT, f"frame_{i:03d}.npy"))
    d = (arr.astype(np.int16) - b1.astype(np.int16))[:, :, 0]
    g1_list.append((delays[i], i, d[::2, ::2]))
g1_list.sort()
flat = np.stack([x[2] for x in g1_list], axis=0).reshape(8, -1)

ws = [
    [1, 1, 1, 1, 1, -1, -1, -1],
    [1, 1, 1, -1, -1, 1, -1, 1],
    [1, 1, -1, 1, -1, -1, 1, 1],
    [1, 1, -1, -1, 1, 1, 1, -1],
    [1, -1, 1, 1, -1, 1, 1, -1],
    [1, -1, 1, -1, 1, -1, 1, 1],
    [1, -1, -1, 1, 1, 1, -1, 1],
    [1, -1, -1, -1, -1, -1, -1, -1],
]
planes = [((flat.T @ np.array(w, dtype=np.int16)) == 8).astype(np.uint8) for w in ws]

def extract(comb):
    x = planes[comb[0]] ^ planes[comb[1]] ^ planes[comb[2]] ^ planes[comb[3]]
    b = np.packbits(x).tobytes()
    tag = b[:4]
    ln = struct.unpack(">H", b[4:6])[0]
    shard = b[6:6+ln]
    sha = b[6+ln:6+ln+32]
    assert hashlib.sha256(shard).digest() == sha
    return tag, shard

t0, s0 = extract((3, 4, 5, 6))
t1, s1 = extract((1, 2, 4, 7))
print(t0, len(s0), t1, len(s1))
payload = (s0 + s1).decode("utf-8")
out_json = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\ldr.json"
with open(out_json, "w", encoding="utf-8") as f:
    f.write(payload)
print(json.dumps(json.loads(payload), indent=2))
