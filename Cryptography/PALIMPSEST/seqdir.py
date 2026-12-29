"""Is the direction a property of the whole press (chain) or hidden per-wheel state? Tabulate sign patterns per press."""
import json, collections
from solve import *
res = json.load(open('anychild.json'))
c = collections.Counter(); ex = []
for k in sorted(res):
    if len(res[k]) != 1: continue
    for t, (old, sq) in enumerate(res[k][0]):
        chain = ' '.join(f"{w}{'+' if d>0 else '-'}{'E' if (old[w]+d)%26 in ENG[w] else '.'}{'e' if old[w] in ENG[w] else '_'}" for w, d, s in sq)
        ex.append(chain)
        for i, (w, d, s) in enumerate(sq):
            c[(('seed' if s < 0 else 'driven'), 'oldE' if old[w] in ENG[w] else 'old.', '+' if d > 0 else '-', 'newE' if (old[w]+d)%26 in ENG[w] else 'new.')] += 1
for x, n in sorted(c.items()): print(x, n)
print('\n'.join(ex[:45]))
