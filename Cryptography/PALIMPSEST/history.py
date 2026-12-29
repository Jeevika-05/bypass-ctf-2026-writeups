"""Per-wheel direction history inside uniquely solved words: does a wheel's direction flip, and after what?"""
import json
from solve import *
res = json.load(open('anychild.json'))
for k in sorted(res):
    if len(res[k]) != 1: continue
    print(k, end=': ')
    seq = {}
    for t, (old, sq) in enumerate(res[k][0]):
        s = {w: d for w, d, _ in sq}
        for w, d, src in sq:
            v = (old[w] + d) % 26
            seq.setdefault(w, []).append(f"{t}{'+' if d > 0 else '-'}{'E' if v in ENG[w] else '.'}{'s' if src < 0 else ('d' if src == PAR[w] else 'u')}")
    print({w: ' '.join(v) for w, v in sorted(seq.items())})
