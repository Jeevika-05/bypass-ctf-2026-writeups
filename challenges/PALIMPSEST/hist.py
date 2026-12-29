"""Does direction depend on history (displacement from the message start, keypress number)?  GF(2) and atom tests."""
import json, itertools
from solve import *
from walkrec import words
res = json.load(open('anychild.json'))
M_ = {m['id']: m for m in json.load(open(D+'samples.json'))['messages']}
rows = {w: [] for w in range(10)}      # (feature dict, neg)
def add(old, start, tabs, w, neg):
    rows[w].append((dict(old=old, start=start, t=tabs, disp=[((old[i]-start[i]+13) % 26) - 13 for i in range(10)]), neg))
for k, sols in res.items():
    if len(sols) != 1: continue
    mid, i = k.split('.'); m = M_[mid]; base = sum(m['word_lengths'][:int(i)])
    for t, (old, sq) in enumerate(sols[0]):
        for w, s, src in sq: add(old, m['start_windows'], base+t, w, int(s < 0))
for r in json.load(open(D+'short_records.json'))['records']:
    win = r['start_windows']
    for t, new in enumerate(r['windows_after_each_press']):
        for w in range(10):
            d = (new[w]-win[w]) % 26
            if d: add(win, r['start_windows'], t, w, int(d == 25))
        win = new
from gf2lib import solvable
e = lambda o: [int(o[i] in ENG[i]) for i in range(10)]
feats = {
 'disp parity': lambda f: [d & 1 for d in f['disp']],
 'disp parity + t': lambda f: [d & 1 for d in f['disp']] + [f['t'] & 1],
 'disp parity + old parity + t': lambda f: [d & 1 for d in f['disp']] + [x & 1 for x in f['old']] + [f['t'] & 1],
 'disp parity + E + t': lambda f: [d & 1 for d in f['disp']] + e(f['old']) + [f['t'] & 1],
 'disp bits + t bits': lambda f: [(d >> b) & 1 for d in f['disp'] for b in (0, 1, 2)] + [(f['t'] >> b) & 1 for b in range(6)],
 'start E + E': lambda f: e(f['start']) + e(f['old']),
}
for name, fn in feats.items():
    out = []
    for w in range(10):
        vec = [sum(b << i for i, b in enumerate(fn(f) + [1])) for f, y in rows[w]]
        ok, rank = solvable(vec, [y for f, y in rows[w]])
        if ok: out.append((w, len(rows[w]), rank, 'informative' if len(rows[w]) > rank + 3 else 'vacuous'))
    print(name, out)
# global single atoms
atoms = {}
allrows = [(w, f, y) for w in range(10) for f, y in rows[w]]
def score(fn, name):
    e_ = sum(int(fn(w, f)) ^ y for w, f, y in allrows); atoms[name] = min(e_, len(allrows) - e_)
for m in (2, 3, 4, 5, 8, 10, 13):
    for k in range(m):
        score(lambda w, f: (f['t'] + k) % m < m // 2, f't+{k} mod {m}')
        score(lambda w, f: (f['t'] + w + k) % m < m // 2, f't+w+{k} mod {m}')
        score(lambda w, f: (sum(f['disp']) + k) % m < m // 2, f'sumdisp+{k} mod {m}')
        score(lambda w, f: (sum(map(abs, f['disp'])) + k) % m < m // 2, f'absdisp+{k} mod {m}')
        score(lambda w, f: (f['disp'][w] + k) % m < m // 2, f'disp[w]+{k} mod {m}')
        score(lambda w, f: (f['disp'][max(PAR[w], 0)] + k) % m < m // 2, f'disp[p]+{k} mod {m}')
print('n', len(allrows), 'neg', sum(y for *_, y in allrows), sorted(atoms.items(), key=lambda x: x[1])[:5])
