# Mosaic of Salt: jigsaw of 7x7 PPM tiles (rotations only). Backtracking with edge-distance threshold and dark exterior edges.
import json, sys, base64, itertools
import numpy as np
sys.setrecursionlimit(10000)
obs = {e['name']: e for e in json.load(open(sys.argv[1]))['observations']}
card = obs['mural-card.json']['json']; S = card['size']; anchor = card['anchor']; TH = card['threshold']
def ppm(b):
    parts = b.split(None, 4)  # P6 w h max data  (data may start after one whitespace)
    assert parts[0] == b'P6'
    w, h = int(parts[1]), int(parts[2]); i = b.index(b'255') + 4
    return np.frombuffer(b[i:i + w * h * 3], dtype=np.uint8).reshape(h, w, 3).astype(int)
tiles = {}
for n, e in obs.items():
    if n.startswith('tiles/'):
        tiles[n[6:-4]] = ppm(base64.b64decode(e['base64']))
ids = sorted(tiles); print(len(ids), 'tiles', tiles[ids[0]].shape)
assert len(ids) == S * S
ori = {}   # (id, r) -> image rotated r quarter turns clockwise
for t in ids:
    for r in range(4): ori[(t, r)] = np.rot90(tiles[t], -r)
dark = lambda v: bool((v <= 6).all())
edges = {}
for k, im in ori.items():
    edges[k] = dict(top=im[0, 1:-1], bottom=im[-1, 1:-1], left=im[1:-1, 0], right=im[1:-1, -1])
isdark = {k: {s: dark(v) for s, v in e.items()} for k, e in edges.items()}
keys = list(ori)
def hdist(a, b): return int(np.abs(edges[a]['right'] - edges[b]['left']).sum())
def vdist(a, b): return int(np.abs(edges[a]['bottom'] - edges[b]['top']).sum())
H = {}; V = {}
for a in keys:
    for b in keys:
        if a[0] == b[0]: continue
        if not isdark[a]['right'] and not isdark[b]['left'] and hdist(a, b) <= TH: H.setdefault(a, set()).add(b)
        if not isdark[a]['bottom'] and not isdark[b]['top'] and vdist(a, b) <= TH: V.setdefault(a, set()).add(b)
print('dark edges counts', sum(isdark[k][s] for k in keys for s in ('top',)), 'H pairs', sum(len(v) for v in H.values()))
grid = [[None] * S for _ in range(S)]; used = set(); sols = []
def need(r, c):  # required darkness of each side by position
    return dict(top=(r == 0), left=(c == 0), bottom=(r == S - 1), right=(c == S - 1))
def fits(k, r, c):
    nd = need(r, c)
    return all(isdark[k][s] == nd[s] for s in nd)
def rec(pos):
    if len(sols) > 5: return
    if pos == S * S: sols.append([row[:] for row in grid]); return
    r, c = divmod(pos, S)
    for k in keys:
        if k[0] in used: continue
        if pos == 0 and k[0] != anchor: continue
        if not fits(k, r, c): continue
        if c > 0 and k not in H.get(grid[r][c - 1], ()): continue
        if r > 0 and k not in V.get(grid[r - 1][c], ()): continue
        grid[r][c] = k; used.add(k[0])
        rec(pos + 1)
        used.discard(k[0]); grid[r][c] = None
rec(0)
print('solutions', len(sols))
assert len(sols) >= 1
g = sols[0]
ans = ','.join(f'{g[r][c][0]}:{g[r][c][1]}' for r in range(S) for c in range(S)); print(ans)
open(sys.argv[2], 'w').write(ans)
