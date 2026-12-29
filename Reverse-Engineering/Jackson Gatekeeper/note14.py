#!/usr/bin/env python3
"""Note 14: brute-force the 16-bit register VM opcode map and reverse the program."""
import json, hashlib, itertools
d = json.load(open('work/page14.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
OPS = ['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR']
def ex(op, r, a, b, inv=False):
    if op == 'XOR': r[a] ^= b
    elif op == 'ADD': r[a] = (r[a] + (-b if inv else b)) & 0xFFFF
    elif op == 'ROT':
        n = (-b if inv else b) % 16
        r[a] = ((r[a] << n) | (r[a] >> (16 - n))) & 0xFFFF
    elif op == 'SWAP': r[a], r[b] = r[b], r[a]
    elif op == 'MIX': r[a] = (r[a] + (-r[b] if inv else r[b])) & 0xFFFF
    elif op == 'MUL': r[a] = r[a] * (pow(2*b+1, -1, 65536) if inv else 2*b+1) & 0xFFFF
    elif op == 'ANDXOR': r[a] ^= r[b] & 0xFFF0
codes = sorted({i[0] for i in o['program']})
assert len(codes) == 7
def ok(m, pr):
    before, ins, after = pr
    r = before[:]
    for c, a, b in ins:
        if m[c] in ('SWAP','MIX','ANDXOR') and (b >= len(r) or a == b): return False
        ex(m[c], r, a, b)
    return r == after
sols = [m for m in (dict(zip(codes, n)) for n in itertools.permutations(OPS))
        if all(ok(m, pr) for pr in o['probes'])]
print('solutions', len(sols), sols)
r = o['terminal'][:]
for c, a, b in reversed(o['program']):
    ex(sols[0][c], r, a, b, inv=True)
ans = ','.join(map(str, r))
assert hashlib.sha256(ans.encode()).hexdigest() == o['answer_sha256']
print(ans)
open('work/answer14.txt', 'w').write(ans)
