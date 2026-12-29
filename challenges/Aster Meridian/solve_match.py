#!/usr/bin/env python3
"""Find the six 11x11 colour plates inside the 96x96 atlas (all 8 orientations).
usage: python solve_match.py [Aster_Meridian.png]"""
import sys
import numpy as np
from PIL import Image

img = np.array(Image.open(sys.argv[1] if len(sys.argv) > 1 else "Aster_Meridian.png").convert("RGB"))
PAL = np.array([(189,199,220), (218,175,155), (155,188,167), (180,202,172),
                (218,201,160), (158,190,200), (171,165,190)])

def colour(y, x):
    d = np.abs(PAL - img[y, x].astype(int)).sum(1)
    assert d.min() < 6, (x, y, img[y, x])
    return int(d.argmin())

atlas = np.array([[colour(90 + 10*r, 35 + 10*c) for c in range(96)] for r in range(96)])
ORIGIN = dict(A=(1020,112), B=(1308,112), C=(1596,112), D=(1020,438), E=(1308,438), F=(1596,438))
plates = {k: np.array([[colour(y + 25*r + 1, x + 25*c + 1) for c in range(11)] for r in range(11)])
          for k, (x, y) in ORIGIN.items()}

def orient(a, o):                       # o = 0..7 : rotate o%4 quarter turns, mirror if o >= 4
    a = np.rot90(a, o % 4)
    return np.fliplr(a) if o >= 4 else a

def search():
    win = np.lib.stride_tricks.sliding_window_view(atlas, (11, 11))
    hits = {}
    for k, p in plates.items():
        res = []
        for o in range(8):
            score = (win == orient(p, o)).sum((2, 3))
            for r, c in zip(*np.nonzero(score >= 105)):
                res.append((int(score[r, c]), int(r), int(c), o))
        hits[k] = sorted(res, reverse=True)
    return hits

if __name__ == "__main__":
    for k, v in search().items():
        print(k, "(score/121, row, col, orientation):", v[:8])
