#!/usr/bin/env python3
"""Print the presses of words that have at most 2 reconstructions."""
import json
M = json.load(open('work/pal/machine.json')); E = [set(e) for e in M['engage']]
for r in json.load(open('recon_MAXNEG1.json')):
    if 1 <= r['nsols'] <= 2:
        for k, s in enumerate(r['sols']):
            print(r['id'], r['pos'], 'sol', k)
            for t, d in enumerate(s['deltas']):
                w = s['wins'][t]
                print('   w=', ' '.join('%2d' % x for x in w), ''.join('E' if w[i] in E[i] else '.' for i in range(10)),
                      ' d=', ''.join({0: '.', 1: '+', -1: '-'}[x] for x in d))
