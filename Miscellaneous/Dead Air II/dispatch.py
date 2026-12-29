#!/usr/bin/env python3
"""Dispatch / 'The missing patrol': find the check-in order of A-H."""
from itertools import permutations

REPLAY = {2, 3, 7}                      # arrival positions (from Memory)
Q = """G D par H N|H C ear B Y|E E w2 D Y|C F ear C N|E H noon F N|B D par A N|C B par C Y
D B noon H N|G G noon B Y|A F par D N|F B par F Y|D C w2 B N|A C w2 G N|B E w2 C N|D A ear E Y"""
rows = [r.split() for r in Q.replace("\n", "|").split("|")]

def truth(p, x, kind, y):
    a, b = p[x], p[y]
    if kind == "par":  return a % 2 == b % 2
    if kind == "ear":  return a < b
    if kind == "w2":   return abs(a-b) <= 2
    if kind == "noon":                   # check-ins 08:30 .. 15:30 hourly
        d = lambda n: abs(8.5 + (n-1) - 12)
        return d(a) < d(b)

for order in permutations("ABCDEFGH"):
    p = {c: i+1 for i, c in enumerate(order)}
    if all((truth(p, x, k, y) != (p[v] in REPLAY)) == (r == "Y") for v, x, k, y, r in rows):
        print("".join(order))
