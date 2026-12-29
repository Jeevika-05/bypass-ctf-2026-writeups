# Trellis Echo (from Saint Mary's Circuit r12 part 1): fit masks/polarity on training, Viterbi on capture
import json, sys, zlib
d = json.load(open(sys.argv[1]))['observations']
cap = [e['json'] for e in d if e['name'] == 'capture.json'][0]; kn = [e['json'] for e in d if e['name'] == 'known-experiments.json'][0]
par = lambda v: bin(v).count('1') & 1
best = []
for ch in range(3):
    sc = []
    for mask in range(1, 32):
        for pol in (0, 1):
            err = 0
            for t in kn['training']:
                h = 0
                for bi, b in enumerate(int(c) for c in t['input']):
                    x = (h << 1) | b; h = x & 15
                    err += (par(x & mask) ^ pol) != int(t['output'][3 * bi + ch])
            sc.append((err, mask, pol))
    sc.sort(); print(ch, sc[:2]); best.append(sc[0])
masks = [b[1] for b in best]; pols = [b[2] for b in best]
rx = [int(c) for c in cap['encoded']]; n = len(rx) // 3; INF = 10 ** 9
cost = [0] + [INF] * 15; back = []
for i in range(n):
    r = rx[3 * i:3 * i + 3]; nc = [INF] * 16; bk = [None] * 16
    for h in range(16):
        if cost[h] >= INF: continue
        for b in (0, 1):
            x = (h << 1) | b; nh = x & 15
            dd = sum((par(x & m) ^ p) != rr for m, p, rr in zip(masks, pols, r))
            if cost[h] + dd < nc[nh]: nc[nh] = cost[h] + dd; bk[nh] = (h, b)
    cost = nc; back.append(bk)
s = 0; bits = []
for bk in reversed(back):
    h, b = bk[s]; bits.append(b); s = h
bits = bits[::-1]; assert bits[-4:] == [0, 0, 0, 0]; bits = bits[:-4]
bs = bytes(int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))
msg, crc = bs[:-4], int.from_bytes(bs[-4:], 'big'); ok = zlib.crc32(msg) == crc; print(len(bs), ok)
a1 = msg.decode() + '|' + ','.join(map(str, masks)) + '|' + ''.join(map(str, pols)); print(a1)
assert ok
open(sys.argv[2], 'w').write(a1)
