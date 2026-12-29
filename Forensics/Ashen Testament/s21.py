"""Stage 21: Binary Lattice (GF(2) consensus) and Mosaic of Salt (edge-matching backtracking)."""
import json, random, glob, os, collections
q = json.load(open('work/s21/r1/binary-calibration.json')); W = q['width']; tr = q['traces']; rng = random.Random(6)
def solve2(rows):
    piv = {}
    for v, rhs in rows:
        for bit, (pv, pr) in piv.items():
            if v >> bit & 1: v ^= pv; rhs ^= pr
        if not v: return None
        b = v.bit_length() - 1
        for bit, (pv, pr) in list(piv.items()):
            if pv >> b & 1: piv[bit] = (pv ^ v, pr ^ rhs)
        piv[b] = (v, rhs)
    return sum(1 << b for b, (v, r) in piv.items() if r)
masks = []
for j in range(W):
    while True:
        s = solve2([(x | 1 << W, y >> j & 1) for x, y in rng.sample(tr, W + 1)])
        if s is None: continue
        if sum((bin((x | 1 << W) & s).count('1') & 1) != (y >> j & 1) for x, y in tr) <= q['max_faults_per_output_bit']:
            masks.append(s); break
ans = []
for y in q['capture']:
    x = solve2([(m & ((1 << W) - 1), (y >> j & 1) ^ (m >> W)) for j, m in enumerate(masks)])
    ans.append(f'{x:05x}')
a1 = ','.join(ans); print(a1)

card = json.load(open('work/s21/r2/mural-card.json')); N = card['size']; TH = card['threshold']
def load(f):
    b = open(f, 'rb').read(); parts = b.split(maxsplit=4)
    w, h = int(parts[1]), int(parts[2]); data = b[len(b) - w*h*3:]
    return [[data[(y*w+x)*3:(y*w+x)*3+3] for x in range(w)] for y in range(h)]
def rot(img): return [list(r) for r in zip(*img[::-1])]  # one clockwise quarter turn
def edges(img):
    n = len(img)
    return ([img[0][x] for x in range(1, n-1)], [img[y][n-1] for y in range(1, n-1)],
            [img[n-1][x] for x in range(n-2, 0, -1)], [img[y][0] for y in range(n-2, 0, -1)])
opts = {}
for f in glob.glob('work/s21/r2/tiles/*.ppm'):
    img = load(f); tid = os.path.basename(f)[:-4]
    for k in range(4):
        opts[tid, k] = edges(img); img = rot(img)
dark = {key: tuple(max(max(p) for p in e) <= 6 for e in es) for key, es in opts.items()}
def match(a, b): return sum(abs(u - v) for p, r in zip(a, b[::-1]) for u, v in zip(p, r)) <= TH
def shape_ok(key, r, c):
    return dark[key] == (r == 0, c == N-1, r == N-1, c == 0)
right = {a: {b for b in opts if b[0] != a[0] and not dark[a][1] and not dark[b][3] and match(opts[a][1], opts[b][3])} for a in opts}
down = {a: {b for b in opts if b[0] != a[0] and not dark[a][2] and not dark[b][0] and match(opts[a][2], opts[b][0])} for a in opts}
cells = {(r, c): {k for k in opts if shape_ok(k, r, c)} for r in range(N) for c in range(N)}
cells[0, 0] = {k for k in cells[0, 0] if k[0] == card['anchor']}
def propagate(dom):
    changed = True
    while changed:
        changed = False
        for (r, c), v in dom.items():
            keep = v
            if c + 1 < N: keep = {a for a in keep if right[a] & dom[r, c+1]}
            if c > 0: keep = {b for b in keep if any(b in right[a] for a in dom[r, c-1])}
            if r + 1 < N: keep = {a for a in keep if down[a] & dom[r+1, c]}
            if r > 0: keep = {b for b in keep if any(b in down[a] for a in dom[r-1, c])}
            single = {next(iter(d))[0] for cell, d in dom.items() if len(d) == 1 and cell != (r, c)}
            keep = {a for a in keep if a[0] not in single}
            if keep != v:
                if not keep: return None
                dom[r, c] = keep; changed = True
    return dom
sols = []
def search(dom):
    if len(sols) > 1: return
    dom = propagate(dom)
    if dom is None: return
    free = [c for c in dom if len(dom[c]) > 1]
    if not free:
        sols.append({c: next(iter(v)) for c, v in dom.items()}); return
    cell = min(free, key=lambda c: len(dom[c]))
    for k in sorted(dom[cell]):
        d = dict(dom); d[cell] = {k}; search(d)
search(cells)
print('solutions', len(sols))
a2 = ','.join(f'{sols[0][r, c][0]}:{sols[0][r, c][1]}' for r in range(N) for c in range(N))
print(a2)
open('work/s21/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
