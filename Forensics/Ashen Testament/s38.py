"""Stage 38: Mixed Radix and Carved Record Trail."""
import json, base64, hashlib, zlib, struct, math
o = json.load(open('work/s38/r1/observations.json')); B = o['bases']; n = len(B)
def digits(v):
    out = []
    for b in B: v, r = divmod(v, b); out.append(r)
    return out
pairs = [(digits(v), e) for v, e in o['probes']]
perm = []
for j in range(n):
    c = [i for i in range(n) if all(d[i] == e[j] for d, e in pairs)]
    assert len(c) == 1; perm.append(c[0])
d = [0]*n
for j, i in enumerate(perm): d[i] = o['target'][j]
v = 0
for b, x in zip(reversed(B), reversed(d)): v = v*b + x
a1 = str(v); print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s38/r2/observations.json')); img = base64.b64decode(q['image'])
recs = {}; i = img.find(bytes.fromhex('9d5352'))
while i >= 0:
    s = i + 3
    if s + 23 <= len(img):
        n_ = img[s+22]; body = img[s:s+23+n_]; dg = img[s+23+n_:s+39+n_]; crc = img[s+39+n_:s+43+n_]
        if len(crc) == 4 and hashlib.sha256(body).digest()[:16] == dg and zlib.crc32(body + dg) == int.from_bytes(crc, 'big'):
            recs[dg] = (int.from_bytes(body[:2], 'big'), body[6:22], body[23:])
    i = img.find(bytes.fromhex('9d5352'), i + 1)
print('bytes', len(img), 'valid records', len(recs))
chain, dg = [], bytes.fromhex(q['terminal'])
while dg != bytes(16):
    seq, parent, payload = recs[dg]; chain.append((seq, payload)); dg = parent
chain.reverse()
print([s for s, _ in chain])
a2 = b''.join(p for _, p in chain).decode(); print(a2, hashlib.sha256(a2.encode()).hexdigest() == q['answer_sha256'])
open('work/s38/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
