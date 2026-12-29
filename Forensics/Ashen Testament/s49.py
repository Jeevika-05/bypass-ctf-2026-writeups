"""Stage 49: Redundant Delta Log (from s17) and Mosaic of Salt (from s21)."""
import json, itertools, collections, zlib, random, glob, os
o = json.load(open('work/s49/r1/observations.json'))
groups = collections.defaultdict(list)
for seq, key, prev, stored, crc in o['rows']: groups[seq, key, prev, crc].append(stored)
assert len({k[0] for k in groups}) == len(groups)
text = b''
for (seq, key, prev, crc), reps in sorted(groups.items()):
    cols = [[v for v, _ in collections.Counter(c).most_common()] for c in zip(*reps)]
    hits = []
    for st in itertools.product(*cols):
        p, out = prev, bytearray()
        for x in st:
            p = x ^ key ^ p; out.append(p)
        if zlib.crc32(out) == crc and all(sum(a != b for a, b in zip(st, r)) <= 2 for r in reps):
            hits.append(bytes(out))
    assert len(hits) == 1, (seq, hits)
    text += hits[0]
a1 = text.decode()
print(a1)
card = json.load(open('work/s49/r2/mural-card.json')); N = card['size']; TH = card['threshold']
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
for f in glob.glob('work/s49/r2/tiles/*.ppm'):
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
open('work/s49/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
