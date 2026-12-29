#!/usr/bin/env python3
"""Walker model: a stepped wheel w (new window nw) drives parent if nw in engage[w] else an unvisited child.
1) For each of the 21 calibration presses list the seeds s whose walk can produce exactly the stepped set.
2) Search seed = (sum c_j*var_j + k) mod M over 0/1 coefficients of old windows (+pt, ct, press index).
Run: python3 walker_seed.py   (from the challenge folder)"""
import json, itertools, sys
D = 'work/pal/'
m = json.load(open(D + 'machine.json'))
E = [set(x) for x in m['engage']]
par = m['linkage']['parent']
ch = {int(k): v for k, v in m['linkage']['children'].items()}
recs = json.load(open(D + 'short_records.json'))['records']

presses = []
for r in recs:
    w = r['start_windows']
    for i, (p, c) in enumerate(zip(r['plaintext'], r['ciphertext'])):
        nw = r['windows_after_each_press'][i]
        S = {k: (nw[k] - w[k] + 13) % 26 - 13 for k in range(10) if nw[k] != w[k]}
        presses.append(dict(id=f"{r['id']}.{i}", old=list(w), new=list(nw), S=S, pt=ord(p) - 65, ct=ord(c) - 65, n=len(presses)))
        w = nw


def walks(P, seed):
    """all walks from seed (set of visited wheels) under the rule; branching over child choice."""
    res = set()
    def rec(w, vis):
        nxt = []
        if P['new'][w] in E[w]:
            if par[w] >= 0 and par[w] not in vis: nxt = [par[w]]
        else:
            nxt = [c for c in ch[w] if c not in vis]
        if not nxt:
            res.add(frozenset(vis)); return
        for n in nxt:
            rec(n, vis | {n})
    rec(seed, {seed})
    return res


for P in presses:
    P['seeds'] = [s for s in P['S'] if frozenset(P['S']) in walks(P, s)]
    print(P['id'], 'stepped', sorted(P['S']), 'seeds', P['seeds'])

bad = [P['id'] for P in presses if not P['seeds']]
print('presses with no explaining seed:', bad)

# seed search: linear forms mod M
vars_ = lambda P: P['old'] + [P['pt'], P['ct']]
names = [f'w{j}' for j in range(10)] + ['pt', 'ct']
best = []
for mask in range(1, 1 << 12):
    idx = [j for j in range(12) if mask >> j & 1]
    if len(idx) > 4: continue
    for coefs in itertools.product([1, -1], repeat=len(idx)):
        for M in (10, 26, 9, 11):
            for k in range(M):
                ok = 0
                for P in presses:
                    v = vars_(P)
                    val = (sum(c * v[j] for c, j in zip(coefs, idx)) + k) % M
                    if val in P['seeds']: ok += 1
                best.append((ok, M, k, [(c, names[j]) for c, j in zip(coefs, idx)]))
best.sort(key=lambda t: -t[0])
print('total presses', len(presses))
for b in best[:15]: print(b)
