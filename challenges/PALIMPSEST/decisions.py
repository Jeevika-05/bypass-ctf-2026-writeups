#!/usr/bin/env python3
"""Treat the top of each stepped path as a walk down the tree; search shared predicates for each branch decision."""
from atoms import *

data = short()


def depth(w):
    n = 0
    while PAR[w] >= 0:
        w = PAR[w]
        n += 1
    return n


def subtree(u):
    s = {u}
    for c in CH.get(u, []):
        s |= subtree(c)
    return s


stop_rows, stop_y, child_rows, child_y = [], [], [], []
for _, win, d, _pt in data:
    st = [w for w in range(10) if d[w]]
    top = min(st, key=depth)
    u = 0
    while True:
        if CH.get(u):
            stop_rows.append((win, u))
            stop_y.append(u == top)
        if u == top:
            break
        c = next(c for c in CH[u] if top in subtree(c))
        if len(CH[u]) == 2:
            child_rows.append((win, u))
            child_y.append(c == CH[u][1])
        u = c
search(stop_rows, stop_y, 'walk stops at this node')
search(child_rows, child_y, 'walk takes second child')

# which child continues the cascade below a stepped wheel, and does it continue at all
go_rows, go_y, second_rows, second_y = [], [], [], []
for _, win, d, _pt in data:
    for u in range(10):
        if d[u] and CH.get(u):
            kids = [c for c in CH[u] if d[c]]
            top_child = None
            go_rows.append((win, u))
            go_y.append(bool(kids))
            for c in CH[u]:
                second_rows.append((win, c))
                second_y.append(bool(d[c]))
search(go_rows, go_y, 'cascade continues below this stepped wheel')
search(second_rows, second_y, 'this child of a stepped wheel steps')
