import json, zlib
from fractions import Fraction as F
j = json.load(open('work/pages/p9.json'))['evidence'][0]['json']
AL, W = j['alphabet'], j['weights']; T = sum(W)
tag = F(int(j['tag_hex'], 16), 2 ** j['denominator_power'])
cum = [0]
for w in W: cum.append(cum[-1] + w)
low, width = F(0), F(1); out = []
for _ in range(j['length']):
    x = (tag - low) / width
    k = next(i for i in range(len(W)) if F(cum[i], T) <= x < F(cum[i + 1], T))
    out.append(AL[k])
    low += width * F(cum[k], T); width *= F(W[k], T)
assert low <= tag < low + width
msg = ''.join(out); print(msg, zlib.crc32(msg.encode()) == j['crc32'])
open('work/pages/a9.txt', 'w').write(msg)
