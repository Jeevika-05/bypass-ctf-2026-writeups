#!/usr/bin/env python3
"""Note 7: brute-force the six operator tags of a postfix calculator."""
import json, itertools, zlib
d = json.load(open('work/page07.txt'))
p = d['evidence'][0]['json']
F = {'ADD': lambda a, b: a+b, 'SUB': lambda a, b: a-b, 'MUL': lambda a, b: a*b, 'XOR': lambda a, b: a ^ b,
     'ROL': lambda a, b: (a << b % 8) | (a >> (8 - b % 8)), 'MIX': lambda a, b: 3*a + 5*b}
def ev(e, m):
    s = []
    for t in e:
        if isinstance(t, int): s.append(t)
        else:
            b, a = s.pop(), s.pop()
            s.append(F[m[t]](a, b) & 255)
    return s[0]
res = []
for names in itertools.permutations(F):
    m = dict(zip(p['operators'], names))
    res.append((sum(ev(c['expression'], m) == c['result'] for c in p['calibration']), names))
res.sort(reverse=True)
print(res[:3])
m = dict(zip(p['operators'], res[0][1]))
msg = bytes(ev(e, m) for e in p['program'])
print(msg, zlib.crc32(msg), p['crc32'])
assert zlib.crc32(msg) == p['crc32']
ans = msg.decode() + '|' + ','.join(f'{t}:{m[t]}' for t in sorted(m))
print(ans)
open('work/answer07.txt', 'w').write(ans)
