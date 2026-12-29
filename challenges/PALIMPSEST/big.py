"""Large atom search for direction: (expr + k) in engage[j], and expr residues, over old windows."""
import json, itertools
import numpy as np
from solve import *
exec(open('learn.py').read().split("print('unique")[0])
rows = []   # (old, wheel, src, seed, neg)
for k, t, old, sq in data:
    for w, s, src in sq: rows.append((old, w, src, sq[0][0], int(s < 0)))
for r in json.load(open(D+'short_records.json'))['records']:
    win = r['start_windows']
    for new in r['windows_after_each_press']:
        mv = [w for w in range(10) if new[w] != win[w]]
        for w in mv: rows.append((win, w, None, None, int((new[w]-win[w]) % 26 == 25)))
        win = new
rows_d = [r for r in rows if r[2] is not None]   # with known driver

def build(rs, with_driver):
    def roles(old, w, src, seed):
        p = PAR[w]; ch = CH[w]; sb = [c for c in CH[p] if c != w] if p >= 0 else []
        r = {'w': w, 'p': p if p >= 0 else w, 'c1': ch[0] if ch else w, 'c2': ch[1] if len(ch) > 1 else w,
             'sib': sb[0] if sb else w, 'gp': PAR[p] if p > 0 else w}
        if with_driver:
            r['src'] = src if src >= 0 else w; r['seed'] = seed
        return r
    names = None; vals = []
    for old, w, src, seed, y in rs:
        V = {f'abs{i}': old[i] for i in range(10)}
        R = roles(old, w, src, seed)
        V.update({n: old[x] for n, x in R.items()})
        V['idx:w'] = w
        V.update({'idx:' + n: x for n, x in R.items() if n != 'w'})
        base = list(V)
        for a, b in itertools.combinations(base, 2):
            V[f'{a}+{b}'] = V[a] + V[b]; V[f'{a}-{b}'] = V[a] - V[b]
        V['total'] = sum(old)
        for a in base: V[f'total-{a}'] = V['total'] - V[a]; V[f'total+{a}'] = V['total'] + V[a]
        V['wdot'] = sum(i*old[i] for i in range(10))
        V['wdot+ow'] = V['wdot'] + old[w]
        V['nE'] = sum(old[i] in ENG[i] for i in range(10))
        names = list(V); vals.append([V[n] for n in names])
    return names, np.array(vals).T

def run(rs, with_driver, label):
    names, X = build(rs, with_driver)
    y = np.array([r[4] for r in rs], bool); wheels = np.array([r[1] for r in rs])
    E = np.array([[i in ENG[j] for i in range(26)] for j in range(10)] +
                 [[i < 13 for i in range(26)], [i % 2 == 0 for i in range(26)]], bool)
    own = E[:10][wheels]                     # engage set of the moving wheel
    par = E[:10][[PAR[w] if PAR[w] >= 0 else w for w in wheels]]
    best = []; bw = {w: (99, None) for w in range(10)}
    def consider(A_, desc):
        e = (A_ ^ y).sum(1); e2 = np.minimum(e, len(y) - e)
        i = int(np.argmin(e2)); best.append((int(e2[i]), desc(i)))
        for w in range(10):
            m = wheels == w; yy = y[m]; e = (A_[:, m] ^ yy).sum(1); e2 = np.minimum(e, len(yy) - e); i = int(np.argmin(e2))
            if e2[i] < bw[w][0]: bw[w] = (int(e2[i]), desc(i))
    for k in range(26):
        Z = (X + k) % 26
        for j in range(len(E)):
            consider(E[j][Z], lambda i: f'({names[i]}+{k})%26 in set{j}')
        for lab, T in (('own', own), ('par', par)):
            consider(T[np.arange(len(y))[None, :], Z], lambda i: f'({names[i]}+{k})%26 in {lab}set')
    for m in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13):
        Z = X % m
        for t in range(1, m):
            consider(Z < t, lambda i: f'{names[i]} mod {m} < {t}')
            consider(Z == t - 1, lambda i: f'{names[i]} mod {m} == {t-1}')
    print(label, 'n', len(y), 'neg', int(y.sum()), 'exprs', len(names))
    print('  global', sorted(best)[:5])
    for w in range(10): print('  wheel', w, int((wheels == w).sum()), int(y[wheels == w].sum()), bw[w])

run(rows_d, True, 'unique-word moves')
