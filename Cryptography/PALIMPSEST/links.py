"""Direction along the drive chain: seed direction, and same/opposite between driver and driven wheel."""
import json, collections
from solve import *
res = json.load(open('anychild.json'))
seeds = collections.Counter(); link = collections.Counter()
for k in sorted(res):
    if len(res[k]) != 1: continue
    for t, (old, sq) in enumerate(res[k][0]):
        prev = {}
        for w, d, src in sq:
            if src < 0: seeds[d] += 1
            else:
                up = 'up' if src != PAR[w] else f'down-c{CH[src].index(w)+1}'
                link[(up, 'same' if d == prev[src] else 'opp', 'driver' + ('+' if prev[src] > 0 else '-'))] += 1
            prev[w] = d
print('seed directions', seeds)
for x, n in sorted(link.items()): print(x, n)
