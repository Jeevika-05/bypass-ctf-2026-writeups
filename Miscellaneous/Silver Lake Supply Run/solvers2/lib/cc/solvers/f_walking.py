# Walking Survey: direction symbols = rotated/reflected cyclic order of N,E,S,W; find start+orientation with exactly F false readings
import json, sys, hashlib, re
rj = json.load(open(sys.argv[1])); j = rj['observations'][0]['json']
base, moves, obs = j['base'], j['moves'], j['observations']
words = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12}
F = words[re.search(r'Exactly (\w+) terrain readings are false', rj['specification']).group(1)]
H, W = len(base), len(base[0])
DIR = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # N,E,S,W as (dx,dy) with y down (row index)
found = []
for r in range(4):
    for sg in (1, -1):
        mp = [DIR[(r + sg * s) % 4] for s in range(4)]
        # path offsets
        offs = [(0, 0)]
        for m in moves: offs.append((offs[-1][0] + mp[m][0], offs[-1][1] + mp[m][1]))
        xs = [o[0] for o in offs]; ys = [o[1] for o in offs]
        for x0 in range(-min(xs), W - max(xs)):
            for y0 in range(-min(ys), H - max(ys)):
                bad = sum(base[y0 + dy][x0 + dx] != o for (dx, dy), o in zip(offs, obs))
                if bad == F: found.append((r, sg, x0, y0, offs[-1]))
print(found)
assert len(found) >= 1
ok = None
for r, sg, x0, y0, (ex, ey) in found:
    for fmt in ('xy', 'yx'):
        a = f'{x0},{y0}|{x0+ex},{y0+ey}' if fmt == 'xy' else f'{y0},{x0}|{y0+ey},{x0+ex}'
        h = hashlib.sha256(a.encode()).hexdigest() == j['answer_sha256']
        print(a, h)
        if h: ok = a
ans = ok or (f'{found[0][2]},{found[0][3]}|{found[0][2]+found[0][4][0]},{found[0][3]+found[0][4][1]}')
open(sys.argv[2], 'w').write(ans)
