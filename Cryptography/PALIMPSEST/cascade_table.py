#!/usr/bin/env python3
"""For every stepped wheel with children: old/new window, engaged flags, which children stepped."""
from dataset import *

for tag, win, d, pt in short() + reconstructed():
    for u in range(10):
        if d[u] and CH.get(u):
            new = (win[u] + d[u]) % 26
            kids = ''.join('%d%s ' % (c, '+' if d[c] > 0 else '-') for c in CH[u] if d[c])
            par = PAR[u]
            top = par < 0 or not d[par]
            print('%-8s u=%d%s %s old=%2d%s new=%2d%s kids: %-8s | c-old %s' % (
                tag, u, '+' if d[u] > 0 else '-', 'TOP' if top else '   ', win[u], '*' if win[u] in ENG[u] else ' ', new, '*' if new in ENG[u] else ' ', kids,
                ' '.join('%d:%2d%s' % (c, win[c], '*' if win[c] in ENG[c] else ' ') for c in CH[u])))
