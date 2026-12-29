#!/usr/bin/env python3
"""Jackson's Lost Patrol: original PNG -> flag.  Usage: python3 solve.py <image.png>
Needs numpy, Pillow, ortools, and solvers.py beside this file."""
import base64, contextlib, hashlib, hmac, html, io, itertools, json, os, re, struct, sys, zlib
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import solvers

def chunks(png):
    i = 8
    while i < len(png):
        n = struct.unpack('>I', png[i:i+4])[0]
        yield png[i+4:i+8], png[i+8:i+8+n]
        i += 12 + n

def pixels(png):
    return np.array(Image.open(io.BytesIO(png)).convert('RGB'))

def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def orientations(m):
    for t in (m, m.T):
        for r in range(4):
            yield np.rot90(t, r)

# ---- stage 1: terrain survey -> token ----
def survey_token(png):
    meta = json.loads(dict(chunks(png))[b'tEXt'].split(b'\0', 1)[1])
    s, im = meta['survey'], pixels(png)
    palette = [tuple(c) for c in s['palette']]
    centres = []
    for panel in s['panels']:
        k = panel['panel']
        P = im[:, 31*k:31*k+31]
        where = {tuple(map(int, P[y, x])): (x, y) for y in range(31) for x in range(31)}
        anchor = [np.array(where[tuple(c)]) for c in s['anchor_colors']]
        b = anchor[0]
        A = np.column_stack([anchor[1] - b, anchor[2] - b])
        assert all(tuple((A @ l + b) % 31) == tuple(a) for l, a in zip(panel['anchors'], anchor))
        grid = np.full((31, 31), -1)
        for y in range(31):
            for x in range(31):
                X, Y = (A @ (x, y) + b) % 31
                c = tuple(map(int, P[Y, X]))
                grid[y, x] = palette.index(c) if c in palette else -1
        windows = sliding_window_view(grid, (5, 5))
        for sighting in panel['sightings']:
            hits = set()
            for v in orientations(np.array(sighting)):
                miss = (windows != v).sum((2, 3))
                clean = (windows >= 0).all((2, 3))
                hits |= {(int(x) + 2, int(y) + 2) for y, x in zip(*np.nonzero((miss <= 2) & clean))}
            assert len(hits) == 1
            centres.append([k, *hits.pop()])
    token = hashlib.sha256(json.dumps(centres, separators=(',', ':')).encode()).hexdigest()
    return token, meta, len(centres)

# ---- stage 2: decrypt the caPT chunk ----
def open_archive(png, token, meta):
    info, blob = meta['archive'], dict(chunks(png))[b'caPT']
    key, nonce = hashlib.sha256(token.encode()).digest(), bytes.fromhex(info['nonce'])
    stream = b''.join(hmac.new(key, nonce + struct.pack('>I', i), 'sha256').digest()
                      for i in range(len(blob) // 32 + 1))
    out = zlib.decompress(xor(blob, stream))
    assert hashlib.sha256(out).hexdigest() == info['sha256']
    return out

# ---- stage 3: plates on the letter atlas -> dispatch ----
# Read by eye from the image: the number on each plate cell, and the letter of
# each distinct glyph shape, both in the order this script meets them.
NUMBERS = """10 15 06 04 13 03 02 12 16 05 01 08 11 14 09 07
07 13 01 15 06 02 08 04 16 14 10 09 05 03 11 12
02 05 06 04 11 10 14 07 13 08 09 01 15 12 03 03
13 15 02 14 08 07 05 04 09 01 11 12 10 06 03 09
14 05 15 10 11 07 12 08 06 13 04 01 02 03 05 13
01 04 07 12 14 09 10 15 06 02 08 11""".split()
GLYPHS = 'RKUVQECGIBLMNFSDYAO42JZ'

def dispatch(png):
    f = json.loads(next(b for t, b in chunks(png) if t == b'tEXt' and b.startswith(b'field-record')).split(b'\0', 1)[1])
    im = pixels(png)
    x0, y0, cell, n = f['atlas']
    atlas = im[y0:y0+cell*n:cell, x0:x0+cell*n:cell]
    plates = [im[py+2:py+pc*s:pc, px+2:px+pc*s:pc] for px, py, pc, s in f['plates']]
    colours = sorted({tuple(c) for p in plates for c in p.reshape(-1, 3).tolist()})
    index = lambda m: np.array([[colours.index(tuple(c)) for c in row] for row in m.tolist()])
    windows = sliding_window_view(index(atlas), (11, 11))
    options = []
    for plate in plates:
        found = []
        for o, v in enumerate(orientations(index(plate))):
            for y, x in zip(*np.nonzero((windows != v).sum((2, 3)) <= 20)):
                found.append((int(x), int(y), o))
        options.append(found)
    def broken(pick):
        return sum((pick[a][0]-pick[b][0])**2 + (pick[a][1]-pick[b][1])**2 != d for a, b, d in f['range2'])
    fits = [p for p in itertools.product(*options) if broken(p) == f['faults']]
    assert len(fits) == 1
    cells, shapes = [], []
    for i, ((px, py, pc, size), (x, y, o)) in enumerate(zip(f['plates'], fits[0])):
        place = list(orientations(np.arange(121).reshape(11, 11)))[o]
        for r in range(11):
            for c in range(11):
                tile = im[py+pc*r:py+pc*r+pc, px+pc*c:px+pc*c+pc]
                if (tile != tile[2, 2]).any():          # numbered cell
                    (vy,), (vx,) = np.nonzero(place == r*11 + c)
                    ax, ay = x0 + cell*(x + int(vx)), y0 + cell*(y + int(vy))
                    cells.append(i)
                    shapes.append((im[ay:ay+cell, ax:ax+cell].astype(int).sum(2) < 250).tobytes())
    seen = list(dict.fromkeys(shapes))
    letters = [GLYPHS[seen.index(s)] for s in shapes]
    text = ''.join(l for p in range(6) for _, l in sorted(
        (int(num), l) for num, l, i in zip(NUMBERS, letters, cells) if i == p))
    return base64.b32decode(text + '=' * (-len(text) % 8)).decode()

# ---- stage 4: walk the encrypted records ----
def walk(png, key):
    records = {struct.unpack('>I', b[:4])[0]: b[4:] for t, b in chunks(png) if t == b'aSTr'}
    for seq in range(1, len(records) + 1):
        data = records[seq]
        stream = hashlib.shake_256(b'BT' + struct.pack('>I', seq) + key.encode()).digest(len(data))
        page = zlib.decompress(xor(data, stream)).decode()
        articles = re.findall(r'<article>(.*?)</article>', page, re.S)
        if not articles:
            return page
        answers, titles = [], []
        for art in articles:
            title = html.unescape(re.search(r'<h2>(.*?)</h2>', art, re.S).group(1))
            blobs = {}
            for script in re.findall(r'<script type="application/json">(.*?)</script>', art, re.S):
                blobs.update({x['name']: x['json'] for x in json.loads(script)})
            with contextlib.redirect_stdout(io.StringIO()):
                answers.append(solvers.S[title](blobs, '', art))
            titles.append(title.split(':')[0])
        print(f'  record {seq:2d} solved: {", ".join(titles)}', flush=True)
        key = '\n'.join(answers)

if __name__ == '__main__':
    first = open(sys.argv[1], 'rb').read()
    token, meta, count = survey_token(first)
    print(f'[1] {count} sightings placed\n    token = {token}')
    second = open_archive(first, token, meta)
    print(f'[2] caPT decrypted: {len(second)} bytes, SHA-256 matches')
    key = dispatch(second)
    print(f'[3] {key}')
    print('[4] record chain')
    print('FLAG:', walk(second, key))
