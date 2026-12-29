#!/usr/bin/env python3
"""Edge decisions below a stepped parent (does child c step?), with the parent's old or new window."""
from atoms import *

data = short() + reconstructed()
for label in ('old', 'new-parent', 'new-all'):
    for which in (0, 1):
        rows, y = [], []
        for _, win, d, _pt in data:
            new = [(a + b) % 26 for a, b in zip(win, d)]
            for u in range(10):
                if d[u] and CH.get(u) and len(CH[u]) > which:
                    c = CH[u][which]
                    if label == 'old':
                        w = win
                    elif label == 'new-all':
                        w = new
                    else:
                        w = list(win)
                        v = u
                        while v >= 0:
                            w[v] = new[v]
                            v = PAR[v]
                    rows.append((w, c))
                    y.append(bool(d[c]))
        search(rows, y, 'child index %d, %s windows' % (which, label))
