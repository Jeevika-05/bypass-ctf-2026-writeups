#!/usr/bin/env python3
"""Note 3: recover instruction packing, then opcodes + export bus, then reverse the program."""
import json, base64, itertools, collections
from vm8 import recover, reverse
d = json.load(open('work/page03.txt'))
ev = {e['name']: e for e in d['evidence']}
fx = ev['assembler-fixtures.json']['json']
ct = ev['compound-traces.json']['json']

fits = []
for order in itertools.permutations(range(3)):
    masks, score = [], 0
    for pos, f in enumerate(order):
        c = collections.Counter(x['logical'][f] ^ bytes.fromhex(x['packed'])[pos] for x in fx['fixtures'])
        mask, n = c.most_common(1)[0]
        masks.append(mask); score += n
    fits.append((score, order, masks))
fits.sort(reverse=True)
score, order, masks = fits[0]
print('packing', fits[:2])

def unpack(raw):
    assert len(raw) % 3 == 0
    out = []
    for i in range(0, len(raw), 3):
        f = [0, 0, 0]
        for pos in range(3):
            f[order[pos]] = raw[i + pos] ^ masks[pos]
        out.append(tuple(f))
    return out

traces = [(bytes.fromhex(t['before']), unpack(bytes.fromhex(t['packed_stream'])),
           bytes.fromhex(t['exported_after'])) for t in ct['traces']]
sols = recover(traces, ct['registers'])
print('solutions', len(sols))
m, perm = sols[0]
prog = unpack(base64.b64decode(ev['program.bin']['base64']))
init = reverse(m, perm, prog, bytes.fromhex(ev['terminal.json']['json']['exported']))
ans = '|'.join([init.hex(), ','.join(map(str, order)), ','.join(map(str, masks)),
                ','.join(map(str, perm)), ','.join(f'{o}:{m[o]}' for o in sorted(m))])
print(ans)
open('work/answer03.txt', 'w').write(ans)
