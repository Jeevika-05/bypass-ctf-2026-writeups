# Carved Record Trail: follow the digest chain from the zero parent to the trusted terminal
import base64, hashlib, json, re, struct, zlib

j = json.load(open("stage01/r0/observations.json"))
img = base64.b64decode(j["image"])
recs = {}
for m in re.finditer(re.escape(bytes.fromhex("9d5352")), img):
    p = m.start() + 3
    if p + 23 > len(img):
        continue
    n = img[p + 22]
    body = img[p:p + 23 + n]
    digest = img[p + 23 + n:p + 39 + n]
    crc = img[p + 39 + n:p + 43 + n]
    if hashlib.sha256(body).digest()[:16] != digest or zlib.crc32(body + digest) != int.from_bytes(crc, "big"):
        continue
    recs[digest] = (struct.unpack(">H", body[:2])[0], body[6:22], body[23:])

path, h = [], bytes.fromhex(j["terminal"])
while h != bytes(16):
    seq, parent, payload = recs[h]
    path.append(payload)
    h = parent
ans = b"".join(reversed(path))
assert hashlib.sha256(ans).hexdigest() == j["answer_sha256"]
print(ans)
open("prev02.txt", "wb").write(ans)
