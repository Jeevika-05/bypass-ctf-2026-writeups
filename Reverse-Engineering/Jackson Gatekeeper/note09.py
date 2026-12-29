#!/usr/bin/env python3
"""Note 9: invert a state machine given its full transition table."""
import json, hashlib
d = json.load(open('work/page09.txt'))
p = d['evidence'][0]['json']
inv = {(s, o): (i, ns) for s, i, o, ns in p['probes']}
assert len(inv) == len(p['probes'])
s, out = 0, ''
for o in p['target']:
    i, s = inv[s, o]
    out += str(i)
assert hashlib.sha256(out.encode()).hexdigest() == p['answer_sha256']
print(out)
open('work/answer09.txt', 'w').write(out)
