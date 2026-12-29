"""Is a wheel's direction a GF(2)-linear (or low-degree) function of the old state? Exact solve per wheel."""
import json, itertools
from solve import *
exec(open('learn.py').read().split("print('unique")[0])
exec('rows={w:[] for w in range(10)}')
for k, t, old, sq in data:
    for w, s, src in sq: rows[w].append((old, int(s < 0), src))
for r in json.load(open(D+'short_records.json'))['records']:
    win = r['start_windows']
    for new in r['windows_after_each_press']:
        for w in range(10):
            d = (new[w]-win[w]) % 26
            if d: rows[w].append((win, int(d == 25), None))
        win = new

def solvable(vecs, ys):
    basis = {}
    for v, y in zip(vecs, ys):
        x = v << 1 | y
        while x >> 1:
            p = x.bit_length() - 1
            if p in basis: x ^= basis[p]
            else: basis[p] = x; break
        else:
            if x & 1: return False, len(basis)
    return True, len(basis)

e = lambda o: [int(o[i] in ENG[i]) for i in range(10)]
cross = lambda o, j: [int(o[i] in ENG[j]) for i in range(10)]
feats = {
 'E': lambda o, w: e(o),
 'parity': lambda o, w: [o[i] & 1 for i in range(10)],
 'E+parity': lambda o, w: e(o) + [o[i] & 1 for i in range(10)],
 'E in own wheel set': lambda o, w: cross(o, w),
 'own set over all sets': lambda o, w: [int(o[w] in ENG[j]) for j in range(10)],
 'E*own': lambda o, w: e(o) + [a & e(o)[w] for a in e(o)],
 'pairs E': lambda o, w: e(o) + [a & b for a, b in itertools.combinations(e(o), 2)],
 'window bits': lambda o, w: [(o[i] >> b) & 1 for i in range(10) for b in range(5)],
 'own onehot': lambda o, w: [int(o[w] == v) for v in range(26)],
}
for name, f in feats.items():
    out = []
    for w in range(10):
        vec = [sum(b << i for i, b in enumerate(f(o, w) + [1])) for o, y, s in rows[w]]
        nfeat = len(f(rows[w][0][0], w)) + 1
        ok, rank = solvable(vec, [y for o, y, s in rows[w]])
        if ok: out.append((w, len(rows[w]), rank, nfeat, 'informative' if len(rows[w]) > rank + 3 else 'vacuous'))
    print(name, out)
