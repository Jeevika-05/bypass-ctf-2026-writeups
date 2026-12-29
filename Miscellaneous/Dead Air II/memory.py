#!/usr/bin/env python3
"""Memory / 'The spliced film': rebuild the 15-bead circle."""
OBS = """D J 1 K,B C 4 L,C J 3 E,H M 4 J,D P 3 L,F G 1 E,E G 3 F,E H 4 Q,A F 2 A,G Q 3 G,B P 1 D,
G N 2 D,F H 2 D,C F 1 N,A J 2 B"""
BEADS = "ABCDEFGHJKLMNPQ"
REPLAY = set("ADF")                      # callers at arrival positions 2, 3, 7
DIRECTION = 1                            # EAST stamp: clockwise film

edges = []
for o in OBS.replace("\n", "").split(","):
    c, a, k, b = o.split()
    if c in REPLAY: a, b = b, a
    edges.append((a, b, DIRECTION * int(k)))

def solve(pos):
    changed = True
    while changed:
        changed = False
        for a, b, k in edges:
            for x, y, d in ((a, b, k), (b, a, -k)):
                if x in pos:
                    want = (pos[x] + d) % 15
                    if y not in pos:
                        if want in pos.values(): return
                        pos[y] = want; changed = True
                    elif pos[y] != want: return
    free = [b for b in BEADS if b not in pos]
    if not free:
        yield "".join(sorted(pos, key=pos.get)); return
    for s in set(range(15)) - set(pos.values()):
        yield from solve({**pos, free[0]: s})

for ring in solve({"G": 0}):             # socket 1 is G
    print(ring)
