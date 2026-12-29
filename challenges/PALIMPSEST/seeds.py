#!/usr/bin/env python3
"""Search the trigger predicate after removing wheels explained by the cascade (parent stepped, new window not engaged, first child)."""
import sys
from atoms import *

data = short() + (reconstructed() if 'recon' in sys.argv else [])
rows, y = [], []
seeds_list = []
for _, win, d, _pt in data:
    seeds = []
    for w in range(10):
        p = PAR[w]
        carried = p >= 0 and d[p] and CH[p][0] == w and (win[p] + 1) % 26 not in ENG[p]
        if carried:
            continue
        rows.append((win, w))
        y.append(d[w] != 0)
        if d[w]:
            seeds.append(w)
    seeds_list.append(seeds)
print('seeds per press:', seeds_list)
search(rows, y, 'trigger')
