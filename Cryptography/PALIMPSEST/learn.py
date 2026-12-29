"""From the uniquely solved words, collect child-choice, direction and seed events and look for what decides them."""
import json
from solve import *
res = json.load(open('anychild.json'))
data = []          # (word, press, old_windows, [(w,s,src)...])
for k, sols in res.items():
    if len(sols) == 1:
        for t, (old, sq) in enumerate(sols[0]): data.append((k, t, old, [tuple(x) for x in sq]))
print('unique-word presses', len(data))
print('\nCHILD choice (node: old>new, chosen)')
ch = []
for k, t, old, sq in data:
    s = {w: d for w, d, src in sq}
    for w, d, src in sq:
        if src >= 0 and PAR[w] == src and len(CH[src]) == 2:
            ch.append((src, old[src], (old[src] + s[src]) % 26, CH[src].index(w), old, s[src], d))
for u in (0, 1, 2, 3):
    for i in (0, 1):
        print(' node', u, 'child', i + 1, 'new windows', sorted(c[2] for c in ch if c[0] == u and c[3] == i))
print('\nDIRECTION (wheel: old windows going +1 / -1)')
for w in range(10):
    for d in (1, -1):
        print(' w', w, d, sorted(old[w] for k, t, old, sq in data for x, s, src in sq if x == w and s == d))
print('\nSEEDS', [(sq[0][0]) for k, t, old, sq in data])
