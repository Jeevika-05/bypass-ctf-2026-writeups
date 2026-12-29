#!/usr/bin/env python3
"""SIGABA idea: is a trigger wheel the output of a fixed signal sent through part of the wheel stack?"""
import itertools
from collections import Counter
from dataset import *

W, WI, PATH = M['wiring'], M['wiring_inverse'], M['letter_path']
data = short()
seeds = []
for _, win, d, pt in data:
    st = {w for w in range(10) if d[w]}
    seeds.append({w for w in st if PAR[w] < 0 or PAR[w] not in st})


def treepath(w):
    p = []
    while w >= 0:
        p.append(w)
        w = PAR[w]
    return p


routes = {}
for seq_name, seq in (('path', PATH), ('rpath', PATH[::-1]), ('idx', list(range(10))), ('ridx', list(range(9, -1, -1)))):
    for i in range(10):
        for j in range(i + 1, 11):
            routes['%s[%d:%d]' % (seq_name, i, j)] = seq[i:j]
for w in range(10):
    routes['up%d' % w] = treepath(w)
    routes['down%d' % w] = treepath(w)[::-1]
best = []
for (rn, route), (tn, table) in itertools.product(routes.items(), (('fwd', W), ('inv', WI), ('raw', W))):
    out = []
    for _, win, d, pt in data:
        row = []
        for x in range(26):
            y = x
            for w in route:
                y = table[w][(y + win[w]) % 26] if tn == 'raw' else (table[w][(y + win[w]) % 26] - win[w]) % 26
            row.append(y)
        out.append(row)
    for x in range(26):
        for s in (1, -1):
            c = Counter()
            for row, sd in zip(out, seeds):
                for t in sd:
                    c[(t - s * row[x]) % 10] += 1
                    break
            for k, n in c.most_common(1):
                hit = sum((s * row[x] + k) % 10 in sd for row, sd in zip(out, seeds))
                best.append((hit, rn, tn, x, s, k))
best.sort(reverse=True)
print(len(best), 'candidates; presses', len(data))
for b in best[:10]:
    print(b)
