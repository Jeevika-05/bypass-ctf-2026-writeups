#!/usr/bin/env python3
"""Floor plan / 'Two runners': BFS over (Mira, Dev, dial, bars)."""
from collections import deque

GRID = ["*....#",
        "...+#.",
        "|#..#.",
        ".*.#..",
        ".....#",
        "..|.+#"]
DIRS = "NESW"
VEC = {"N": (-1, 0), "E": (0, 1), "S": (1, 0), "W": (0, -1)}
cell = lambda s: (int(s[1]) - 1, "ABCDEF".index(s[0]))
EXITS = {"East": (cell("F3"), cell("A4")), "West": (cell("D3"), cell("A6"))}

def walk(pos, d, opened):
    r, c = pos[0] + VEC[d][0], pos[1] + VEC[d][1]
    if not (0 <= r < 6 and 0 <= c < 6) or GRID[r][c] == "#" or (GRID[r][c] == "|" and not opened):
        return pos, False               # blocked: stays, no "entry"
    return (r, c), True

def solve(goal):
    start = (cell("B6"), cell("F2"), 0, False)
    q, seen = deque([(start, "")]), {start}
    while q:
        (m, v, dial, opened), path = q.popleft()
        if (m, v) == goal and dial == 0 and opened:
            return path
        if len(path) == 32:
            continue
        for cmd in DIRS:
            devcmd = DIRS[(DIRS.index(cmd) + dial) % 4]   # both read the OLD state
            m2, em = walk(m, cmd, opened)
            v2, ev = walk(v, devcmd, opened)
            if m2 == v2 or (m2 == v and v2 == m):
                continue                                  # link killed
            d2, o2 = dial, opened
            for pos, entered in ((m2, em), (v2, ev)):
                if entered:
                    t = GRID[pos[0]][pos[1]]
                    if t == "*": d2 = (d2 + 1) % 4
                    if t == "+": o2 = not o2
            s = (m2, v2, d2, o2)
            if s not in seen:
                seen.add(s)
                q.append((s, path + cmd))

for name, goal in EXITS.items():
    p = solve(goal)
    print(name, p, len(p) if p else None)
