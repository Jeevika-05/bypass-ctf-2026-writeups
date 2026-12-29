#!/usr/bin/env python3
"""Note 15: opcode->modulus by brute force, then reverse the conditional updates."""
import json, hashlib, itertools
d = json.load(open('work/page15.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
def ex(mod, r, a, b, c, inv=False):
    if r[b] % mod < r[c] % mod:
        r[a] = (r[a] + (-r[b] if inv else r[b])) & 255
    else:
        r[a] ^= r[c]
codes = sorted({i[0] for i in o['program']})
sols = []
for mods in itertools.permutations((3, 5, 7, 11)):
    m = dict(zip(codes, mods))
    good = True
    for before, ins, after in o['probes']:
        r = before[:]
        for code, a, b, c in ins:
            ex(m[code], r, a, b, c)
        if r != after:
            good = False; break
    if good: sols.append(m)
print('solutions', sols)
r = o['terminal'][:]
for code, a, b, c in reversed(o['program']):
    ex(sols[0][code], r, a, b, c, inv=True)
ans = bytes(r).hex()
assert hashlib.sha256(ans.encode()).hexdigest() == o['answer_sha256']
print(ans)
open('work/answer15.txt', 'w').write(ans)
