#!/usr/bin/env python3
"""Note 13: fit each letter's affine map mod 65537 from probes, run the program backwards."""
import json, hashlib, itertools
d = json.load(open('work/page13.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
p = o['p']
f = {}
for L in sorted(set(o['program'])):
    pts = [(x, y) for l, x, y in o['probes'] if l == L]
    best = (0, 0, 0)
    for (x1, y1), (x2, y2) in itertools.combinations(pts, 2):
        if (x1 - x2) % p == 0: continue
        a = (y1 - y2) * pow(x1 - x2, -1, p) % p
        b = (y1 - a * x1) % p
        best = max(best, (sum((a*x + b - y) % p == 0 for x, y in pts), a, b))
    print(L, 'fit', best[0], '/', len(pts))
    f[L] = best[1:]
s = o['terminal']
for L in reversed(o['program']):
    a, b = f[L]
    s = (s - b) * pow(a, -1, p) % p
assert hashlib.sha256(str(s).encode()).hexdigest() == o['answer_sha256']
print(s)
open('work/answer13.txt', 'w').write(str(s))
