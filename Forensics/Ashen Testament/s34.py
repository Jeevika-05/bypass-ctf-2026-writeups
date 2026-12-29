"""Stage 34: Textile Codec (MTF+RLE+BWT recovery, CRC chain) and Perspective Survey (robust homography)."""
import json, glob, collections, struct, zlib, hashlib, itertools
from fractions import Fraction
d = 'work/s34/r1/'
card = json.load(open(d + 'archive-card.json')); cal = json.load(open(d + 'codec-calibration.json'))
table = [None]*95
for w in cal['witnesses']: table[w['index']] = collections.Counter(w['observations']).most_common(1)[0][0]
assert sorted(table) == list(range(32, 127))
def ibwt(last, primary):
    order = sorted(range(len(last)), key=lambda i: (last[i], i))
    out = bytearray(); p = order[primary]
    for _ in range(len(last)):
        out.append(last[p]); p = order[p]
    return bytes(out)
blocks = []
for f in sorted(glob.glob(d + 'weaves/*.dat')):
    b = open(f, 'rb').read(); crc, size, parent = struct.unpack('>IHB', b[:7]); runs = b[7:]
    if len(runs) % 2: continue
    mtf, out, ok = list(table), bytearray(), True
    for i in range(0, len(runs), 2):
        n, idx = runs[i], runs[i+1]
        if not n or idx >= 95: ok = False; break
        for _ in range(n):
            c = mtf.pop(idx); mtf.insert(0, c); out.append(c)
    if not ok or len(out) != size: continue
    for pr in range(size):
        t = ibwt(out, pr)
        if zlib.crc32(t) == crc:
            blocks.append((t, crc, parent)); break
print('valid blocks', len(blocks))
uniq = {}
for t, crc, parent in blocks:
    if len(t) == 69 and t[2:3] == b'|' and t[:2].isdigit(): uniq[t, parent] = crc
def walk(i, tag, chain):
    if i == card['parts']:
        msg = b''.join(t[3:] for t, _ in chain)
        if chain[-1][1] == card['terminal_crc32']:
            for blob in (msg, b''.join(t for t, _ in chain)):
                if hashlib.sha256(blob).hexdigest() == card['archive_sha256']: yield msg
        return
    for (t, parent), crc in uniq.items():
        if int(t[:2]) in (i,) and parent == tag:
            yield from walk(i+1, crc & 255, chain + [(t, crc)])
starts = [walk(0, 0, [])]
a1 = next((m for g in starts for m in g), None)
a1 = a1.decode(); print(a1)
o = json.load(open('work/s34/r2/observations.json'))
pts = [(x, y, Fraction(u), Fraction(v)) for x, y, u, v in o['control']]
def solve(M):
    n = len(M)
    for c in range(n):
        piv = next((i for i in range(c, n) if M[i][c]), None)
        if piv is None: return None
        M[c], M[piv] = M[piv], M[c]; M[c] = [v / M[c][c] for v in M[c]]
        for i in range(n):
            if i != c and M[i][c]:
                f = M[i][c]; M[i] = [a - f*b for a, b in zip(M[i], M[c])]
    return [r[n] for r in M]
def project(h, x, y):
    den = h[6]*x + h[7]*y + 101
    return None if not den else ((h[0]*x + h[1]*y + h[2])/den, (h[3]*x + h[4]*y + h[5])/den)
for sample in itertools.combinations(pts, 4):
    M = []
    for x, y, u, v in sample:
        M.append([Fraction(t) for t in (x, y, 1, 0, 0, 0, -u*x, -u*y, 101*u)])
        M.append([Fraction(t) for t in (0, 0, 0, x, y, 1, -v*x, -v*y, 101*v)])
    h = solve(M)
    if h and sum(project(h, x, y) == (u, v) for x, y, u, v in pts) >= len(pts) - 5: break
photo = tuple(map(Fraction, o['photograph']))
hits = [f'{x},{y}' for x in range(1, 12) for y in range(1, 12) if project(h, x, y) == photo]
a2 = hits[0]; print(hits, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s34/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
