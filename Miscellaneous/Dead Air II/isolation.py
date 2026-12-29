#!/usr/bin/env python3
"""Isolation / 'The wrong wires': find exactly 5 HOT lines among A-Y."""
from itertools import combinations
from codes import RADIO, CONSOLE, MEMORY, PAD

SRC = {"C": CONSOLE, "M": MEMORY, "R": RADIO}
ROWS = """GKLP C28 M1 28,LPQUW C9 M13 7,DEILY M8 R9 28,OQSTX R3 C34 17,BGIKLP R14 M1 17,ACNQUV M5 R5 24,
DHLMQV C1 M6 0,DHILMU C35 M3 2,GKLPRX M4 R1 20,FJKOT C22 M4 27,IMNPQR M1 C5 34,CDFHNX R10 M4 23,
BCGOTW R14 C17 19,AFIJKO R12 C6 21,APQUV R12 M14 17,IMNRVW C34 M6 3,BKMRVW R13 C11 20,EHIJN M12 C5 0,
CLPQU M6 R1 29,GKLPVY C23 R3 21,CKOSWX M12 C28 32,CJSWX R4 C27 17,FKNOPT C14 M13 6,IMNRT R1 M15 18,
BFRVW R11 C27 16"""
rows = [r.split() for r in ROWS.replace("\n", "").split(",")]
pad = lambda ref: PAD[SRC[ref[0]][int(ref[1:]) - 1]]        # positions count from 1

best = []
for hot in combinations("ABCDEFGHIJKLMNOPQRSTUVWXY", 5):
    ok = sum((len(set(g) & set(hot)) + pad(a) + pad(b)) % 36 == int(m) for g, a, b, m in rows)
    best.append((ok, "".join(hot)))
best.sort(reverse=True)
print("rows:", len(rows), "best:", best[:3])
