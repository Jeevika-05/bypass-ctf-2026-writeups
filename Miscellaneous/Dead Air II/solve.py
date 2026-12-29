#!/usr/bin/env python3
"""Dead Air II: solve all eight stages from the puzzle text (EAST route)."""
from itertools import permutations, combinations
from collections import deque
import sys

# ---------- 1. Power: five lamps ----------
def jobs():
    return {
     1: lambda s: [(x*x+1) % 7 for x in s],
     2: lambda s: [s[i-1] for i in range(5)],
     3: lambda s: [(6-x) % 7 if i % 2 else x for i, x in enumerate(s)],
     4: lambda s: [(6-x) % 7 for x in s],
     5: lambda s: [(s[i]+2*s[(i+1) % 5]) % 7 for i in range(5)],
     6: lambda s: s[::-1]}
J = jobs()
def fire(strip, switches, m):
    s = [int(c) for c in strip]
    for sw in switches: s = J[m[sw]](s)
    return ''.join(map(str, s))
ex = [('60346','BD','46642'), ('30633','FB','21662'), ('60661','EAF','24252')]
maps = [m for m in (dict(zip('ABCDEF', p)) for p in permutations(range(1, 7)))
        if all(fire(a, w, m) == b for a, w, b in ex)]
power_all = {''.join(fire(a, w, m) for a, w in
             [('31256','ADCEBF'), ('32621','CDBAFE'), ('20044','BDFAEC')]) for m in maps}
power = sorted(power_all)[0]
print(f'1 Power      {power}   ({len(maps)} mapping)')

# ---------- 2. Dispatch: missing patrol ----------
Q = """G P D H N|H E C B Y|E W E D Y|C E F C N|E N H F N|B P D A N|C P B C Y|D N B H N
G N G B Y|A P F D N|F P B F Y|D W C B N|A W C G N|B W E C N|D E A E Y""".replace('\n','|').split('|')
Q = [q.split() for q in Q]
REPLAY_SLOTS = {2, 3, 7}                      # given by the Memory gate camera
def truth(kind, x, y):
    if kind == 'P': return x % 2 == y % 2
    if kind == 'E': return x < y
    if kind == 'W': return abs(x-y) <= 2
    if kind == 'N': return abs(x-4.5) < abs(y-4.5)     # 12:00 is slot 4.5
orders = []
for p in permutations('ABCDEFGH'):
    at = {c: i+1 for i, c in enumerate(p)}
    if all((truth(k, at[x], at[y]) ^ (at[v] in REPLAY_SLOTS)) == (r == 'Y')
           for v, k, x, y, r in Q):
        orders.append(''.join(p))
order = orders[0]
replay = {order[i-1] for i in REPLAY_SLOTS}
print(f'2 Dispatch   {order}          replayed: {" ".join(sorted(replay))}')

# ---------- 3. Radio: borrowed voices ----------
tape = dict(zip('ABCDEFGH', ['1546230','5236410','3452016','6514203',
                             '3621504','3254601','1320546','1635204']))
drift = [d for d in range(7) if (2*d) % 7 == 5 and (5*d) % 7 == 2]
roster = order[0] + order[:0:-1]              # first, then last, then backwards
radio = ''
for n, digit in enumerate(power):
    who = roster[n % 8]
    reel = tape[who][::-1] if who in replay else tape[who]
    radio += reel[(int(digit) + drift[0]*n) % 7]
print(f'3 Radio      {radio}   drift {drift[0]}')

# ---------- 4. Floor plan: two scouts ----------
G = ['*....#', '...+#.', '|#..#.', '.*.#..', '.....#', '..|.+#']
DIRS = 'NESW'; STEP = {'N':(0,-1), 'E':(1,0), 'S':(0,1), 'W':(-1,0)}
def cell(s): return ('ABCDEF'.index(s[0]), int(s[1])-1)
def move(p, d, opened):
    x, y = p[0]+STEP[d][0], p[1]+STEP[d][1]
    if not (0 <= x < 6 and 0 <= y < 6) or G[y][x] == '#' or (G[y][x] == '|' and not opened):
        return p
    return (x, y)
def step(state, c):
    m, dv, dial, opened = state
    m2 = move(m, c, opened)
    d2 = move(dv, DIRS[(DIRS.index(c)+dial) % 4], opened)
    if m2 == d2 or (m2 == dv and d2 == m): return None
    for old, new in ((m, m2), (dv, d2)):
        if new != old:
            x, y = new
            if G[y][x] == '+': opened = not opened
            if G[y][x] == '*': dial = (dial+1) % 4
    return (m2, d2, dial, opened)
start = (cell('B6'), cell('F2'), 0, False)
goal = (cell('F3'), cell('A4'), 0, True)
seen, queue, path = {start: ''}, deque([start]), None
while queue and path is None:
    s = queue.popleft()
    for c in DIRS:
        t = step(s, c)
        if t and t not in seen:
            seen[t] = seen[s]+c; queue.append(t)
            if t == goal: path = seen[t]; break
def run(cmds):
    s = start
    for c in cmds:
        s = step(s, c)
        if s is None: return False
    return s == goal
works = 'works' if run('NNEESEENESSSWWWESNW') else 'FAILS'
print(f'4 Floor      {len(path)} moves          recorded route {works}')

# ---------- 5. Console: relay rack ----------
plates = {
 'A':('B2',[(-1,1),(0,1),(0,0),(-1,0)]), 'B':('C1',[(0,0),(-1,0),(-1,-1),(-1,-2)]),
 'C':('C5',[(0,-1),(1,-1),(0,0),(1,0)]), 'D':('A6',[(0,0),(0,-1),(0,-2),(0,-3)]),
 'E':('B5',[(1,-1),(1,0),(0,0),(0,-1)]), 'F':('E5',[(0,0),(1,0),(0,1),(1,1)]),
 'G':('B3',[(-1,1),(-1,0),(0,0),(1,0)]), 'H':('F1',[(0,1),(0,0),(1,1),(1,0)]),
 'I':('F3',[(0,-1),(0,0),(-1,-1),(-1,0)])}
places = {}
for name, (screw, off) in plates.items():
    sx, sy = cell(screw); out = set()
    for _ in range(4):
        cs = frozenset((sx+a, sy+b) for a, b in off)
        if all(0 <= x < 6 and 0 <= y < 6 for x, y in cs): out.add(cs)
        off = [(-b, a) for a, b in off]       # quarter turn about the screw
    places[name] = out
racks = []
def fit(names, used):
    if not names:
        racks.append(''.join(used[(x, y)] for y in range(6) for x in range(6))); return
    n = names[0]
    for cs in places[n]:
        if not cs & used.keys(): fit(names[1:], {**used, **{c: n for c in cs}})
fit(list(plates), {})
rack = racks[0]
print(f'5 Console    {rack}')

# ---------- 6. Memory: spliced film ----------
F = """DJ1K BC4L CJ3E HM4J DP3L FG1E EG3F EH4Q AF2A GQ3G BP1D GN2D FH2D CF1N AJ2B""".split()
beads = 'ABCDEFGHJKLMNPQ'
rules = []
for who, a, n, b in F:
    if who in replay: a, b = b, a
    rules.append((a, int(n), b))
loops = []
def place(pos):
    for a, n, b in rules:
        if a in pos and b in pos:
            if (pos[a]+n) % 15 != pos[b]: return
        elif a in pos or b in pos:
            new, at = (b, pos[a]+n) if a in pos else (a, pos[b]-n)
            if at % 15 in pos.values(): return
            return place({**pos, new: at % 15})
    if len(pos) == 15:
        loops.append(''.join(sorted(pos, key=pos.get))); return
    free = next(c for c in beads if c not in pos)
    for i in range(15):
        if i not in pos.values(): place({**pos, free: i})
place({'G': 0})
memory = loops[0]
print(f'6 Memory     {memory}')

# ---------- 7. Isolation: the wrong wires ----------
src = {'C': rack, 'M': memory, 'R': radio}
T = """GKLP C28 M1 28|LPQUW C9 M13 7|DEILY M8 R9 28|OQSTX R3 C34 17|BGIKLP R14 M1 17
ACNQUV M5 R5 24|DHLMQV C1 M6 0|DHILMU C35 M3 2|GKLPRX M4 R1 20|FJKOT C22 M4 27
IMNPQR M1 C5 34|CDFHNX R10 M4 23|BCGOTW R14 C17 19|AFIJKO R12 C6 21|APQUV R12 M14 17
IMNRVW C34 M6 3|BKMRVW R13 C11 20|EHIJN M12 C5 0|CLPQU M6 R1 29|GKLPVY C23 R3 21
CKOSWX M12 C28 32|CJSWX R4 C27 17|FKNOPT C14 M13 6|IMNRT R1 M15 18|BFRVW R11 C27 16"""
tests = []
for row in T.replace('\n', '|').split('|'):
    g, a, b, meter = row.split()
    pad = sum(int(src[p[0]][int(p[1:])-1], 36) for p in (a, b))
    tests.append((set(g), pad, int(meter)))
sols = [''.join(h) for h in combinations('ABCDEFGHIJKLMNOPQRSTUVWXY', 5)
        if all((len(g & set(h)) + pad) % 36 == m for g, pad, m in tests)]
print(f'7 Isolation  {" ".join(sols)}')
hot = set(sols[0])

# ---------- 8. Shut down ----------
pos, hand, letters = 0, 1, ''
for i in range(15):
    who = order[i % 8]
    if who in replay: hand = -hand
    hop = int(radio[i]) + 1
    pos = (pos + hand*hop) % 15
    bead = memory[pos]
    line = 'ABCDEFGHIJKLMNOPQRSTUVWXY'[(int(bead, 36) + i) % 25]
    heat = 'HOT' if line in hot else 'COLD'
    at = (pos + (hop if heat == 'HOT' else -hop)) % 36
    letters += rack[at]
    if '-v' in sys.argv: print(f'   beat {i+1:2d}  {who} hop {hop} bead {bead} line {line} {heat:4} rack {at+1:2d} -> {rack[at]}')
print(f'8 Commit     {letters}')

# ---------- verification against the in-game recovered records ----------
recovered = ['061001535311534', 'EADCGBFH', '303402665624101',
             'AABBHHAAGBHHGGGBIIEECCIIEECCFFDDDDFF', 'GALFNPDMHBKJQCE', 'BDRUX']
print('matches recovered records:', [power, order, radio, rack, memory, sols[0]] == recovered)
print('Commit string:', letters)
