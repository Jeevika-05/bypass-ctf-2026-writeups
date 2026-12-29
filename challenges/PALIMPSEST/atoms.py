#!/usr/bin/env python3
"""Search shared per-wheel predicates (one atom, or XOR/AND/OR of two) for 'does wheel w step' and 'which sign'."""
import itertools
import sys
import numpy as np
from dataset import *


def relatives(w):
    p = PAR[w]
    sib = [s for s in CH.get(p, []) if s != w] if p >= 0 else []
    i = M['letter_path'].index(w)
    return {'self': w, 'par': p, 'gp': PAR[p] if p >= 0 else -1,
            'c1': CH[w][0] if CH.get(w) else -1, 'c2': CH[w][1] if len(CH.get(w, [])) > 1 else -1,
            'sib': sib[0] if sib else -1, 'root': 0,
            'lprev': M['letter_path'][i - 1] if i else -1, 'lnext': M['letter_path'][i + 1] if i < 9 else -1,
            'prev': w - 1, 'next': w + 1 if w < 9 else -1}


def build(rows):
    """rows: list of (windows, wheel). Returns (names, bool matrix atoms x rows)."""
    keys = list(relatives(0))
    idx = np.array([[relatives(w)[k] for k in keys] for _, w in rows])          # rows x rel
    win = np.array([list(x) + [0] for x, _ in rows])                            # column 10 = missing wheel
    idx = np.where(idx < 0, 10, idx)
    present = idx != 10
    R = np.arange(len(rows))[:, None]
    val = win[R, idx]                                                           # rows x rel
    eng = np.zeros((11, 26), bool)
    for c in range(10):
        eng[c, list(ENG[c])] = True
    names, atoms = [], []
    total = win[:, :10].sum(1)
    quantities = []
    for a, ka in enumerate(keys):
        quantities.append((ka, val[:, a], present[:, a]))
    for (a, ka), (b, kb) in itertools.combinations(enumerate(keys), 2):
        quantities.append((ka + '+' + kb, val[:, a] + val[:, b], present[:, a] & present[:, b]))
        quantities.append((ka + '-' + kb, val[:, a] - val[:, b], present[:, a] & present[:, b]))
        quantities.append((kb + '-' + ka, val[:, b] - val[:, a], present[:, a] & present[:, b]))
    quantities.append(('sum', total, np.ones(len(rows), bool)))
    quantities.append(('sum-self', total - val[:, 0], np.ones(len(rows), bool)))
    for qn, q, pres in quantities:
        shifted = (q[None, :] + np.arange(26)[:, None]) % 26                    # k x rows
        for c, kc in enumerate(keys):
            m = eng[idx[:, c][None, :], shifted] & pres[None, :]
            for k in range(26):
                names.append('(%s%+d) in E[%s]' % (qn, k, kc))
                atoms.append(m[k])
        for k in range(26):                                                     # engage set of another wheel count: none
            pass
        for mod in (2, 3, 4, 5, 13):
            for r in range(mod):
                names.append('(%s)%%26%%%d==%d' % (qn, mod, r))
                atoms.append(((q % 26) % mod == r) & pres)
        for v in range(26):
            names.append('(%s)%%26<%d' % (qn, v))
            atoms.append(((q % 26) < v) & pres)
    for c, kc in enumerate(keys):
        names.append('has ' + kc)
        atoms.append(present[:, c])
    A = np.array(atoms)
    _, first = np.unique(np.packbits(A, axis=1), axis=0, return_index=True)
    first.sort()
    return [names[i] for i in first], A[first]


def search(rows, y, label, pairs=True):
    names, A = build(rows)
    y = np.array(y, bool)
    print('==', label, 'samples', len(y), 'positive', int(y.sum()), 'atoms', len(names), flush=True)
    err1 = np.minimum((A ^ y).sum(1), (~A ^ y).sum(1))
    order = np.argsort(err1)
    for i in order[:6]:
        neg = (A[i] ^ y).sum() > (~A[i] ^ y).sum()
        print('  1-atom errors', err1[i], ('NOT ' if neg else '') + names[i])
    if not pairs:
        return
    # pairs: any boolean function of two atoms = majority vote in each of the four cells
    Af = A.astype(np.float32)
    yf = y.astype(np.float32)
    n, ny = len(y), yf.sum()
    ones = Af.sum(1)
    pos = Af @ yf
    best = []
    top = order[:4000]
    for start in range(0, len(top), 200):
        t = top[start:start + 200]
        n11 = Af[t] @ Af.T
        p11 = (Af[t] * yf) @ Af.T
        n10 = ones[t][:, None] - n11
        p10 = pos[t][:, None] - p11
        n01 = ones[None, :] - n11
        p01 = pos[None, :] - p11
        n00 = n - n11 - n10 - n01
        p00 = ny - p11 - p10 - p01
        err = sum(np.minimum(p, c - p) for p, c in ((p11, n11), (p10, n10), (p01, n01), (p00, n00)))
        i, j = np.unravel_index(np.argmin(err), err.shape)
        best.append((float(err[i, j]), int(t[i]), int(j)))
    best.sort()
    for e, i, j in best[:6]:
        table = {(a, b): int(y[(A[i] == a) & (A[j] == b)].sum() * 2 > ((A[i] == a) & (A[j] == b)).sum()) for a in (0, 1) for b in (0, 1)}
        print('  2-atom errors', int(e), '|', names[i], '|', names[j], '| table', table)


if __name__ == '__main__':
    data = short() + (reconstructed() if 'recon' in sys.argv else [])
    print('presses', len(data))
    rows, y = [], []
    for _, win, d, _pt in data:
        for w in range(10):
            if d[w]:
                rows.append((win, w))
                y.append(d[w] < 0)
    search(rows, y, 'sign is negative')
    rows = [(win, w) for _, win, d, _pt in data for w in range(10)]
    y = [d[w] != 0 for _, win, d, _pt in data for w in range(10)]
    search(rows, y, 'wheel steps')
