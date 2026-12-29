"""Overlook Milepost solver. Usage: python -I solve.py Overlook_Milepost.png
Standard library only."""
import sys, json, struct, zlib, hashlib, hmac, base64

data = open(sys.argv[1], 'rb').read()
chunks, p = {}, 8
while p < len(data):
    n, t = struct.unpack('>I4s', data[p:p+8])
    chunks.setdefault(t, b'')
    chunks[t] += data[p+8:p+8+n]
    p += 12 + n
survey = json.loads(chunks[b'tEXt'].split(b'\0', 1)[1])

# --- pixels (8-bit RGB, undo the PNG row filters) ---
W, H = struct.unpack('>II', chunks[b'IHDR'][:8])
raw, prev, rows, q = zlib.decompress(chunks[b'IDAT']), bytearray(W*3), [], 0
for _ in range(H):
    f, line = raw[q], bytearray(raw[q+1:q+1+W*3]); q += 1+W*3
    for i in range(W*3):
        a = line[i-3] if i >= 3 else 0
        b = prev[i]
        c = prev[i-3] if i >= 3 else 0
        if f == 1: line[i] = (line[i]+a) & 255
        elif f == 2: line[i] = (line[i]+b) & 255
        elif f == 3: line[i] = (line[i]+(a+b)//2) & 255
        elif f == 4:
            pa, pb, pc = abs(b-c), abs(a-c), abs(a+b-2*c)
            line[i] = (line[i]+(a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
    rows.append([tuple(line[i:i+3]) for i in range(0, W*3, 3)]); prev = line

M = survey['chart_width']
legend = [tuple(c) for c in survey['legend']]
marks = [tuple(c) for c in survey['landmark_palette']]

def solve3(eqs):
    """Gauss-Jordan mod 37 for a*x + b*y + c = v."""
    A = [[x % M, y % M, 1, v % M] for x, y, v in eqs]
    for col in range(3):
        piv = next(r for r in range(col, len(A)) if A[r][col])
        A[col], A[piv] = A[piv], A[col]
        inv = pow(A[col][col], -1, M)
        A[col] = [v*inv % M for v in A[col]]
        for r in range(len(A)):
            if r != col:
                A[r] = [(u - A[r][col]*v) % M for u, v in zip(A[r], A[col])]
    assert all(row[3] == 0 for row in A[3:]), 'landmarks not affine-consistent'
    return [A[i][3] for i in range(3)]

records = []
for ch in sorted(survey['charts'], key=lambda c: c['chart']):
    n = ch['chart']
    grid = [r[n*M:(n+1)*M] for r in rows]
    pos = []
    for colour in marks:
        hit = [(X, Y) for Y in range(M) for X in range(M) if grid[Y][X] == colour]
        assert len(hit) == 1, (n, colour, hit)
        pos.append(hit[0])
    L = ch['landmark_coordinates']
    ax = solve3([(x, y, P[0]) for (x, y), P in zip(L, pos)])
    ay = solve3([(x, y, P[1]) for (x, y), P in zip(L, pos)])
    for obs in ch['range_observations']:
        cand = []
        for x in range(M):
            for y in range(M):
                if [x, y] in L: continue
                if sum((x-a)**2 + (y-b)**2 != d for (a, b), d in zip(L, obs)) == 1:
                    cand.append((x, y))
        assert len(cand) == 1, (n, obs, cand)
        x, y = cand[0]
        X = (ax[0]*x + ax[1]*y + ax[2]) % M
        Y = (ay[0]*x + ay[1]*y + ay[2]) % M
        records.append([n, x, y, legend.index(grid[Y][X])])

token = hashlib.sha256(json.dumps(records, separators=(',', ':')).encode()).hexdigest()
print('records:', json.dumps(records, separators=(',', ':')))
print('token:', token)

nb = survey['notebook']
print('page keys:', sorted(nb['pages'][0]))
salt = bytes.fromhex(nb['salt'])
answer = token
for page in sorted(nb['pages'], key=lambda r: r['number']):
    n, body = page['number'], base64.b64decode(page['body'])
    key = hashlib.sha256(answer.encode() + salt).digest()
    stream, c = b'', 0
    while len(stream) < len(body):
        stream += hmac.new(key, struct.pack('>HI', n, c), hashlib.sha256).digest(); c += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(body, stream)))
    if 'sha256' in page:
        assert hashlib.sha256(plain).hexdigest() == page['sha256'], 'bad hash'
    print('--- note', n, '---'); print(plain.decode())
    break
