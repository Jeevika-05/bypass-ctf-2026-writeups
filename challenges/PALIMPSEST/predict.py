"""Search wheel-relative predicates that decide (a) direction of a moved wheel, (b) which child is driven."""
import json, itertools
import numpy as np
from solve import *
exec(open('learn.py').read().split("print('unique")[0])

def sib(w): 
    p = PAR[w]
    return [c for c in CH[p] if c != w] if p >= 0 else []
def roles(w):
    r = {'w': w, 'p': PAR[w] if PAR[w] >= 0 else None, 'c1': CH[w][0] if CH[w] else None,
         'c2': CH[w][1] if len(CH[w]) > 1 else None, 'sib': (sib(w) or [None])[0], 'root': 0,
         'gp': PAR[PAR[w]] if PAR[w] > 0 else None}
    return r
def sub(u): return [u] + [x for c in CH[u] for x in sub(c)]
def anc(u): return [] if PAR[u] < 0 else [PAR[u]] + anc(PAR[u])

def atoms(old, new, w, extra):
    A_ = {}; r = roles(w)
    V = {}
    for nm, x in r.items():
        for tag, vec in (('o', old), ('n', new)):
            V[tag + nm] = None if x is None else vec[x]
    for nm, x in r.items():
        for tag, vec in (('o', old), ('n', new)):
            v = V[tag + nm]
            A_[f'{tag}{nm} even'] = v is not None and v % 2 == 0
            A_[f'{tag}{nm}<13'] = v is not None and v < 13
            for nm2, y in r.items():
                A_[f'{tag}{nm} in E[{nm2}]'] = v is not None and y is not None and v in ENG[y]
                A_[f'{tag}{nm}+13 in E[{nm2}]'] = v is not None and y is not None and (v + 13) % 26 in ENG[y]
    for a, b in itertools.combinations(list(V), 2):
        x, y = V[a], V[b]; ok = x is not None and y is not None
        A_[f'{a}<{b}'] = ok and x < y
        A_[f'{a}+{b} even'] = ok and (x + y) % 2 == 0
        A_[f'({a}-{b})%26<13'] = ok and (x - y) % 26 < 13
        for nm, z in r.items():
            A_[f'({a}+{b}) in E[{nm}]'] = ok and z is not None and (x + y) % 26 in ENG[z]
            A_[f'({a}-{b}) in E[{nm}]'] = ok and z is not None and (x - y) % 26 in ENG[z]
            A_[f'({b}-{a}) in E[{nm}]'] = ok and z is not None and (y - x) % 26 in ENG[z]
    for tag, vec in (('o', old), ('n', new)):
        e = [vec[i] in ENG[i] for i in range(10)]
        for nm, S in (('all', range(10)), ('anc', anc(w)), ('sub', sub(w)), ('leaves', [5,6,7,8,9]), ('path', [w] + anc(w))):
            s = sum(vec[i] for i in S)
            for m in (2, 3, 4, 5, 13, 26):
                A_[f'{tag} sum {nm}%{m}<{m//2}'] = s % m < m // 2
            A_[f'{tag} #engaged {nm} even'] = sum(e[i] for i in S) % 2 == 0
            A_[f'{tag} sum {nm}%26 in E[w]'] = s % 26 in ENG[w]
    A_.update(extra)
    # drop atoms that leak the answer: anything built from the new window of the wheel or of its subtree
    import re
    leak = [nm for nm, x in r.items() if x is not None and x in sub(w)]
    bad = [n for n in A_ if any(re.search(r'(^|[( +\-<])n' + l + r'(?![0-9a-z])', n) for l in leak)
           or n.startswith('n sum') or n.startswith('n #') or n == 'new engaged']
    for n in bad: A_[n] = False
    return A_

def build():
    dirs, childs = [], []
    for k, t, old, sq in data:
        new = list(old)
        for w, s, src in sq: new[w] = (new[w] + s) % 26
        for i, (w, s, src) in enumerate(sq):
            depth = len(anc(w))
            dirs.append((atoms(old, new, w, {'is seed': src < 0, 'driven from parent': src >= 0 and src == PAR[w],
                        'driven from child': src >= 0 and src != PAR[w], 'order even': i % 2 == 0, 'depth even': depth % 2 == 0,
                        'press even': t % 2 == 0, 'new engaged': new[w] in ENG[w], 'wheel idx even': w % 2 == 0}), s < 0, w))
            if src >= 0 and PAR[w] == src and len(CH[src]) == 2:
                childs.append((atoms(old, new, src, {'driver moved -1': dict((a, b) for a, b, c in sq)[src] < 0,
                               'driver is seed': sq[0][0] == src, 'press even': t % 2 == 0, 'order even': i % 2 == 0}),
                               CH[src].index(w) == 1, src))
    return dirs, childs

def search(rows, label):
    names = list(rows[0][0])
    M_ = np.array([[bool(r[0][n]) for r in rows] for n in names]); y = np.array([r[1] for r in rows], bool)
    err = (M_ ^ y).sum(1); err = np.minimum(err, len(y) - err); o = np.argsort(err)
    print(label, 'n', len(y), 'positives', int(y.sum()), 'atoms', len(names))
    print('  global best', [(names[i], int(err[i])) for i in o[:6]])
    for node in sorted({r[2] for r in rows}):
        m = np.array([r[2] == node for r in rows]); yy = y[m]
        e = (M_[:, m] ^ yy).sum(1); e = np.minimum(e, len(yy) - e); o = np.argsort(e)
        print('  wheel', node, 'n', len(yy), 'pos', int(yy.sum()), [(names[i], int(e[i])) for i in o[:4]])

if __name__ == '__main__':
    d, c = build()
    search(d, 'DIRECTION -1')
    search(c, 'CHILD 2')
