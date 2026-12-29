import json, sys, zlib, itertools
d = json.load(open(sys.argv[1])); ev = {e['name']: e['json'] for e in d['observations']}
cap, cal = ev['capture.json'], ev['codebook-calibration.json']
print(cal['training'][0], cal['plane_tags'][:3], cap['planes'], cap['word_count'], len(cap['bits']))
def enc(n):  # positions 1..7: p1 p2 d1 p3 d2 d3 d4 ; data MSB-first at 3,5,6,7
    d1, d2, d3, d4 = (n >> 3) & 1, (n >> 2) & 1, (n >> 1) & 1, n & 1
    p1 = d1 ^ d2 ^ d4; p2 = d1 ^ d3 ^ d4; p3 = d2 ^ d3 ^ d4
    return [p1, p2, d1, p3, d2, d3, d4]
tr = [(n, [int(c) for c in o] if isinstance(o, str) else list(o)) for n, o in cal['training']]
score = {}
for i in range(7):
    for c in range(7):
        for pol in (0, 1):
            score[(i, c, pol)] = sum(1 for n, o in tr if o[i] == enc(n)[c] ^ pol)
best = None
for perm in itertools.permutations(range(7)):
    tot = 0; pols = []
    for i, c in enumerate(perm):
        s0, s1 = score[(i, c, 0)], score[(i, c, 1)]; tot += max(s0, s1); pols.append(0 if s0 >= s1 else 1)
    if best is None or tot > best[0]: best = (tot, perm, pols)
print('calibration match', best[0], 'of', 7 * len(tr)); _, perm, pols = best
# plane order
tags = {t['tag']: t['actual_plane'] for t in cal['plane_tags']}
W = cap['word_count']; bits = cap['bits']
planes = {}
for k, tg in enumerate(cap['planes']): planes[tags[tg]] = bits[k * W:(k + 1) * W]
words = [[int(planes[p][w]) for p in range(7)] for w in range(W)]
def hdec(cw):
    b = [0] + cw; s = (b[1] ^ b[3] ^ b[5] ^ b[7]) + 2 * (b[2] ^ b[3] ^ b[6] ^ b[7]) + 4 * (b[4] ^ b[5] ^ b[6] ^ b[7])
    if s: b[s] ^= 1
    return (b[3] << 3) | (b[5] << 2) | (b[6] << 1) | b[7]
nibs = []
for o in words:
    cw = [0] * 7
    for i in range(7): cw[perm[i]] = o[i] ^ pols[i]
    nibs.append(hdec(cw))
by = bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, len(nibs), 2))
ok = zlib.crc32(by[:-4]) == int.from_bytes(by[-4:], 'big'); print(by, ok)
ans = by[:-4].decode() + '|' + ','.join(map(str, perm)) + '|' + ''.join(map(str, pols)); print(ans)
if ok: open(sys.argv[2], 'w').write(ans)
