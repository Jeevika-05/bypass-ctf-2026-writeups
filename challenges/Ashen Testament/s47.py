"""Stage 47: Glass Orchard (lattice + LSB frames) and Projective Alphabet (Mobius map over F257)."""
import json, struct, zlib, hashlib, itertools
def bmp(f):
    b = open(f, 'rb').read(); off = struct.unpack('<I', b[10:14])[0]; w, h = struct.unpack('<ii', b[18:26])
    stride = (w*3 + 3) & ~3; H = abs(h)
    rows = [b[off + i*stride: off + i*stride + w*3] for i in range(H)]
    if h > 0: rows = rows[::-1]
    return w, H, rows
d = 'work/s47/r1/'
card = json.load(open(d + 'plate-card.json')); cols = [bytes(c) for c in card['fiducial_bgr']]
frames = []
for n in range(4):
    w, h, ref = bmp(d + f'plate-{n}-reference.bmp'); _, _, exp = bmp(d + f'plate-{n}-exposed.bmp')
    pts = [[(x, y) for y in range(h) for x in range(w) if ref[y][3*x:3*x+3] == c] for c in cols]
    found = set()
    for o, px, py in itertools.product(*pts):
        ux, uy = px[0]-o[0], px[1]-o[1]; vx, vy = py[0]-o[0], py[1]-o[1]
        if (ux and uy) or (vx and vy) or ux*vx + uy*vy or abs(ux+uy) != abs(vx+vy) or not (ux or uy): continue
        cell = lambda x, y: (o[0] + x*ux + y*vx, o[1] + x*uy + y*vy)
        if not all(0 <= cell(x, y)[0] < w and 0 <= cell(x, y)[1] < h for x in (0, 1, 15) for y in (0, 1, 15)): continue
        for c in range(3):
            bits = []
            for y in range(1, 16):
                for x in range(1, 16):
                    X, Y = cell(x, y); ch = (x + 2*y + c) % 3
                    bits.append((ref[Y][3*X+ch] ^ exp[Y][3*X+ch]) & 1)
            data = bytes(int(''.join(map(str, bits[i:i+8])), 2) for i in range(0, 208, 8))
            if data[1] == 20 and data[0] < 3 and zlib.crc32(data[:22]) == int.from_bytes(data[22:26], 'big'):
                found.add((data[0], data[2:22]))
    print('plate', n, [len(p) for p in pts], found); frames += found
a1 = None
for combo in itertools.permutations(frames, 3):
    if [c[0] for c in combo] == [0, 1, 2]:
        m = b''.join(c[1] for c in combo)
        if zlib.crc32(m) == card['combined_crc32']: a1 = m.decode()
print(a1)
o = json.load(open('work/s47/r2/observations.json')); p = o['p']; INF = 257
def mob(m, x):
    a, b, c, dd = m
    if x == INF: num, den = a, c
    else: num, den = (a*x+b) % p, (c*x+dd) % p
    return INF if den == 0 else num*pow(den, -1, p) % p
import sys; sys.path.append('.')
from gf import solve
pr = o['probes']; best = None
for s in itertools.combinations([q for q in pr if INF not in q], 3):
    for dd, c in ((1, None), (0, 1)):
        if c is None: sol = solve([[x, 1, -x*y % p, y] for x, y in s], p); m = None if sol is None else (sol[0], sol[1], sol[2], 1)
        else: sol = solve([[x, 1, x*y % p] for x, y in s], p); m = None if sol is None else (sol[0], sol[1], 1, 0)
        if m and (m[0]*m[3] - m[1]*m[2]) % p and sum(mob(m, x) == y for x, y in pr) >= len(pr) - 9: best = m; break
    if best: break
inv = {mob(best, x): x for x in range(258)}
a2 = bytes(inv[y] for y in o['target']).decode()
print(best, a2, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s47/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
