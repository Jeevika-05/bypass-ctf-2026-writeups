"""Hidden direction flag test: flip between two moves of a wheel = parity of events on the presses in between (GF(2))."""
import json
from solve import *
from gf2lib import solvable
res = json.load(open('anychild.json'))
def press_feats(old, sq):
    mv = {w: d for w, d, s in sq}
    new = list(old)
    for w, d in mv.items(): new[w] = (new[w] + d) % 26
    f = {}
    for i in range(10):
        f[f'moved{i}'] = int(i in mv); f[f'movedE{i}'] = int(i in mv and new[i] in ENG[i])
        f[f'E{i}'] = int(old[i] in ENG[i]); f[f'En{i}'] = int(new[i] in ENG[i])
        f[f'neg{i}'] = int(mv.get(i) == -1)
    f['one'] = 1
    return f
pairs = {w: [] for w in range(10)}
for k, sols in res.items():
    if len(sols) != 1: continue
    last = {}; hist = []
    for t, (old, sq) in enumerate(sols[0]):
        for w, d, s in sq:
            if w in last:
                t0, d0 = last[w]
                acc = {}
                for f in hist[t0:t]:
                    for n, v in f.items(): acc[n] = acc.get(n, 0) ^ v
                pairs[w].append((acc, int(d != d0)))
            last[w] = (t, d)
        hist.append(press_feats(old, sq))
print('pairs per wheel', {w: (len(v), sum(y for _, y in v)) for w, v in pairs.items()})
sets = {'own events': lambda w: [f'moved{w}', f'movedE{w}', f'E{w}', f'En{w}', 'one'],
        'own+parent+children': lambda w: [f'{p}{x}' for x in [w, max(PAR[w], 0)] + CH[w] for p in ('moved', 'movedE', 'E', 'En')] + ['one']}
for p in ('moved', 'movedE', 'E', 'En', 'neg'):
    sets[p + ' all wheels'] = lambda w, p=p: [f'{p}{i}' for i in range(10)] + ['one']
sets['moved+movedE all'] = lambda w: [f'{p}{i}' for i in range(10) for p in ('moved', 'movedE')] + ['one']
sets['E+moved all'] = lambda w: [f'{p}{i}' for i in range(10) for p in ('moved', 'E')] + ['one']
for name, fn in sets.items():
    out = []
    for w in range(10):
        names = fn(w)
        ok, rank = solvable([sum(a[n] << i for i, n in enumerate(names)) for a, _ in pairs[w]], [y for _, y in pairs[w]])
        if ok: out.append((w, len(pairs[w]), rank, 'informative' if len(pairs[w]) > rank + 3 else 'vacuous'))
    print(name, out)
