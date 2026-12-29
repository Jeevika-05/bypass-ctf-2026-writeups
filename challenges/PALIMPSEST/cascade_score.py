#!/usr/bin/env python3
"""How often does 'first child steps iff parent stepped and parent's new window not in engage[parent]' hold?"""
from dataset import *

for name, rows in (('calibration', short()), ('reconstructed (unconfirmed)', reconstructed())):
    n, bad = 0, []
    for tag, win, d, _pt in rows:
        for u in range(10):
            if d[u] and CH.get(u):
                n += 1
                predicted = (win[u] + d[u]) % 26 not in ENG[u]
                if predicted != bool(d[CH[u][0]]):
                    bad.append((tag, u))
    print(name, 'holds', n - len(bad), 'of', n, 'violations', bad)
