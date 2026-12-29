#!/usr/bin/env python3
"""Console / 'The relay rack': pack nine plates on a 6x6 rack (screws fixed, quarter turns only)."""
P = """A B2 -1,1 0,1 0,0 -1,0
B C1 0,0 -1,0 -1,-1 -1,-2
C C5 0,-1 1,-1 0,0 1,0
D A6 0,0 0,-1 0,-2 0,-3
E B5 1,-1 1,0 0,0 0,-1
F E5 0,0 1,0 0,1 1,1
G B3 -1,1 -1,0 0,0 1,0
H F1 0,1 0,0 1,1 1,0
I F3 0,-1 0,0 -1,-1 -1,0"""
REFLECT = False                                  # EAST stamp: normal plates

options = {}
for line in P.splitlines():
    name, screw, *offs = line.split()
    sx, sy = "ABCDEF".index(screw[0]), int(screw[1]) - 1
    pts = [tuple(map(int, o.split(","))) for o in offs]
    if REFLECT: pts = [(-e, s) for e, s in pts]
    opts = set()
    for _ in range(4):
        cells = frozenset((sx+e, sy+s) for e, s in pts)
        if all(0 <= x < 6 and 0 <= y < 6 for x, y in cells):
            opts.add(cells)
        pts = [(-s, e) for e, s in pts]          # 90 degrees clockwise (south is +)
    options[name] = opts

def solve(names, grid):
    if not names:
        yield "".join(grid[(x, y)] for y in range(6) for x in range(6))
        return
    n, rest = names[0], names[1:]
    for cells in options[n]:
        if not cells & grid.keys():
            yield from solve(rest, {**grid, **{c: n for c in cells}})

for s in set(solve(sorted(options), {})):
    print(s)
    print("\n".join(s[i:i+6] for i in range(0, 36, 6)))
