#!/usr/bin/env python3
"""Note 12: recover a 32-bit permutation + XOR mask from noisy pairs, invert the target."""
import json, hashlib, struct
d = json.load(open('work/page12.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
pr = o['probes']
mp = []
for ob in range(32):
    c = sorted(((sum(((x >> ib) & 1) ^ m == (y >> ob) & 1 for x, y in pr), ib, m)
                for ib in range(32) for m in (0, 1)), reverse=True)
    assert c[0][0] > c[1][0]
    mp.append(c[0][1:])
assert len({ib for ib, _ in mp}) == 32
out = b''
for y in o['target']:
    x = 0
    for ob, (ib, m) in enumerate(mp):
        x |= (((y >> ob) & 1) ^ m) << ib
    out += struct.pack('<I', x)
for ans in (out.decode(), out.decode().rstrip('\0')):
    if hashlib.sha256(ans.encode()).hexdigest() == o['answer_sha256']:
        break
else:
    raise SystemExit('hash mismatch %r' % out)
print(ans)
open('work/answer12.txt', 'w').write(ans)
