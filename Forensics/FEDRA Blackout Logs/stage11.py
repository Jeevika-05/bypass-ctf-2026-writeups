# Stage 11: reassemble CRC-valid fragments into a digest chain, and solve the seating
import hashlib, itertools, json, struct, zlib

j = json.load(open("stage11/r0/observations.json"))
pages = {}
for h in j["pages"]:
    p = bytes.fromhex(h)
    if zlib.crc32(p[:-4]) == int.from_bytes(p[-4:], "little"):
        fid, idx, n = struct.unpack_from("<IBB", p)
        pages.setdefault((fid, n), {}).setdefault(idx, set()).add(p[6:-4])
frames = {}
for (fid, n), parts in pages.items():
    if len(parts) < n:
        continue
    for combo in itertools.product(*(parts[i] for i in range(n))):
        f = b"".join(combo)
        if (len(f) == 38 and zlib.crc32(f[:-4]) == int.from_bytes(f[-4:], "little")
                and hashlib.blake2s(f[:22], digest_size=12).digest() == f[22:34]):
            frames[f[22:34]] = (f[2:14], f[14:22])
payloads, h = [], bytes.fromhex(j["terminal"])
while h != bytes(12):
    h, payload = frames[h]
    payloads.append(payload)
ans0 = b"".join(reversed(payloads))
assert hashlib.sha256(ans0).hexdigest() == j["answer_sha256"]
ans0 = ans0.decode()

j = json.load(open("stage11/r1/seating.json"))


def ok(pos, c):
    a, b, v = pos[c["a"]], pos[c["b"]], c["value"]
    d = abs(a - b)
    return {"distance": d == v, "before": a < b, "parity": d % 2 == v, "gap": d >= v}[c["kind"]]


found = []
for perm in itertools.permutations(j["names"]):
    pos = {n: i for i, n in enumerate(perm)}
    if all(ok(pos, c) for c in j["constraints"]):
        found.append(",".join(perm))
assert len(found) == 1, len(found)
ans1 = found[0]
print(ans0, ans1, sep="\n")
open("prev_s12.txt", "w", newline="").write(ans0 + "\n" + ans1)
