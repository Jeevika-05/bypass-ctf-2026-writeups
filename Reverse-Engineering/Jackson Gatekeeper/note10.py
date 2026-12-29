#!/usr/bin/env python3
"""Note 10: recover S <- a*S + b*input (mod 65537) from probes and run it backwards."""
import json, hashlib, itertools
d = json.load(open('work/page10.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
p, pr = o['p'], o['probes']
for (s1, u1, n1), (s2, u2, n2) in itertools.combinations(pr, 2):
    det = (s1*u2 - s2*u1) % p
    if not det: continue
    a = (n1*u2 - n2*u1) * pow(det, -1, p) % p
    b = (s1*n2 - s2*n1) * pow(det, -1, p) % p
    fit = sum((a*s + b*u - n) % p == 0 for s, u, n in pr)
    if fit >= 9: break
print('a', a, 'b', b, 'fit', fit, '/', len(pr))
s = o['terminal']
for u in reversed(o['inputs']):
    s = (s - b*u) * pow(a, -1, p) % p
assert hashlib.sha256(str(s).encode()).hexdigest() == o['answer_sha256']
print(s)
open('work/answer10.txt', 'w').write(str(s))
