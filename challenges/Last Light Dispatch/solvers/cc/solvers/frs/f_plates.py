import json, sys, base64, struct, zlib, itertools
import numpy as np
d = json.load(open(sys.argv[1])); ev = {e['name']: e for e in d['observations']}
card = ev['plate-card.json']['json']; print({k: v for k, v in card.items()})
def getb(e): return base64.b64decode(e['json'] if isinstance(e.get('json'), str) else e['base64'])
def bmp(raw):
    off = struct.unpack('<I', raw[10:14])[0]; w, h = struct.unpack('<ii', raw[18:26]); bpp = struct.unpack('<H', raw[28:30])[0]
    assert bpp == 24; rs = (w * 3 + 3) // 4 * 4; a = np.frombuffer(raw[off:off + rs * abs(h)], dtype=np.uint8).reshape(abs(h), rs)[:, :w * 3].reshape(abs(h), w, 3)
    return a[::-1] if h > 0 else a   # top-down array [y][x][bgr]
fid = [tuple(c) for c in card['fiducial_bgr']]
frames = {}
for p in range(4):
    ref = bmp(getb(ev[f'plate-{p}-reference.bmp'])); exp = bmp(getb(ev[f'plate-{p}-exposed.bmp'])); H, W = ref.shape[:2]
    locs = [list(zip(*np.nonzero((ref == np.array(c)).all(axis=2)))) for c in fid]
    print('plate', p, ref.shape, [len(l) for l in locs])
    cands = []
    for (y0, x0) in locs[0]:
        for (y1, x1) in locs[1]:
            u = (x1 - x0, y1 - y0)
            if (u[0] == 0) == (u[1] == 0): continue
            for (y2, x2) in locs[2]:
                v = (x2 - x0, y2 - y0)
                if u[0] * v[0] + u[1] * v[1] != 0: continue
                if abs(u[0]) + abs(u[1]) != abs(v[0]) + abs(v[1]): continue
                xs = [x0 + k * u[0] + m * v[0] for k in (0, 15) for m in (0, 15)]; ys = [y0 + k * u[1] + m * v[1] for k in (0, 15) for m in (0, 15)]
                if min(xs) < 0 or min(ys) < 0 or max(xs) >= W or max(ys) >= H: continue
                cands.append(((x0, y0), u, v))
    print(' candidate lattices', len(cands))
    for (x0, y0), u, v in cands:
        for c in range(3):
            bits = []
            for y in range(1, 16):
                for x in range(1, 16):
                    px, py = x0 + x * u[0] + y * v[0], y0 + x * u[1] + y * v[1]
                    ch = (x + 2 * y + c) % 3
                    bits.append((int(exp[py, px, ch]) ^ int(ref[py, px, ch])) & 1)
            by = bytes(int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, 208, 8))
            if by[1] == 20 and zlib.crc32(by[:22]) == int.from_bytes(by[22:], 'big') and all(32 <= b < 127 for b in by[2:22]):
                print('  valid frame plate', p, 'c', c, 'lattice', (x0, y0), u, v, by[:22]); frames.setdefault(by[0], []).append(by[2:22])
print({k: len(v) for k, v in frames.items()})
for combo in itertools.product(*[frames.get(i, []) for i in range(3)]):
    msg = b''.join(combo)
    if zlib.crc32(msg) == card['combined_crc32']:
        print('FOUND', msg); open(sys.argv[2], 'w').write(msg.decode()); break
