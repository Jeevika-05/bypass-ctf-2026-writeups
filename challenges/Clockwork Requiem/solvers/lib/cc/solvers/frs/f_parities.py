import json, sys, zlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
W = j['width']; n = W * W; known = {int(k): v for k, v in j['known'].items()}
unk = [i for i in range(n) if i not in known]; idx = {c: k for k, c in enumerate(unk)}
rows = []
for p in j['parities']:
    mask = 0; rhs = p['parity']
    for c in p['cells']:
        if c in known: rhs ^= known[c]
        else: mask |= 1 << idx[c]
    rows.append([mask, rhs])
piv = {}
for mask, rhs in rows:
    for col, (m, r) in piv.items():
        if (mask >> col) & 1: mask ^= m; rhs ^= r
    if mask == 0:
        assert rhs == 0, 'inconsistent'; continue
    col = mask.bit_length() - 1
    for c2 in list(piv):
        m2, r2 = piv[c2]
        if (m2 >> col) & 1: piv[c2] = [m2 ^ mask, r2 ^ rhs]
    piv[col] = [mask, rhs]
print('unknowns', len(unk), 'rank', len(piv))
assert len(piv) == len(unk), 'not unique'
val = dict(known)
for col, (m, r) in piv.items(): val[unk[col]] = r
s = ''.join(str(val[i]) for i in range(n)); print(s, zlib.crc32(s.encode()) == j['checksum'])
open(sys.argv[2], 'w').write(s)
