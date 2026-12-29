#!/usr/bin/env python3
"""A Photograph for Sarah: BMP -> token -> 21 sealed notes -> flag.

Usage: python3 -I solve.py A_Photograph_for_Sarah.bmp
Needs: numpy, scipy, Pillow
"""
import base64, collections, hashlib, hmac, io, itertools, json, random, struct, sys, zlib
import numpy as np
from PIL import Image
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp


def image(blob):
    return np.array(Image.open(io.BytesIO(blob)).convert('RGB')).astype(int)


# ---------------------------------------------------------------- stage 1
def load(path):
    raw = open(path, 'rb').read()
    extra = raw[int.from_bytes(raw[2:6], 'little'):]      # data after the BMP
    assert extra[:6] == b'PHOT4\0'
    size = int.from_bytes(extra[6:10], 'little')
    print(f'appended data: {len(extra)} bytes ({extra[:5].decode()})')
    return json.loads(extra[10:10 + size])


def token_from_photos(path, meta):
    px = Image.open(path).convert('L').load()
    bits = ''
    for p in meta['panels']:
        left = p['panel'] * 39
        R = lambda x, y: px[left + x, y]                  # reference tile
        N = lambda x, y: px[left + 20 + x, y]             # transformed negative
        cal = p['calibration']                            # [x, y, X, Y]
        fx, fy = [next((a, b, c) for a in range(19) for b in range(19) for c in range(19)
                       if all((a*q[0] + b*q[1] + c - q[k]) % 19 == 0 for q in cal))
                  for k in (2, 3)]
        s, o = next((s, o) for s in range(1, 251) for o in range(251)
                    if all((s*R(q[0], q[1]) + o - N(q[2], q[3])) % 251 == 0 for q in cal))
        for x, y in p['readout']:
            X = (fx[0]*x + fx[1]*y + fx[2]) % 19
            Y = (fy[0]*x + fy[1]*y + fy[2]) % 19
            diff = ((N(X, Y) - o) * pow(s, -1, 251) - R(x, y)) % 251
            assert diff in (1, 250)
            bits += '1' if diff == 1 else '0'
    return int(bits, 2).to_bytes(len(bits) // 8, 'big').hex()


def decrypt(nb, n, previous):
    page = nb['pages'][n - 1]
    body = base64.b64decode(page['body'])
    key = hashlib.sha256(previous.encode() + bytes.fromhex(nb['salt'])).digest()
    stream, counter = b'', 0
    while len(stream) < len(body):
        stream += hmac.new(key, n.to_bytes(2, 'big') + counter.to_bytes(4, 'big'),
                           hashlib.sha256).digest()
        counter += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(body, stream)))
    assert hashlib.sha256(plain).hexdigest() == page['sha256'], f'note {n}: wrong key'
    return plain


# ---------------------------------------------------------------- notes 1-20
def note01(ev):                                           # marked plate pairs
    card = ev['plate-card.json']
    frames = set()
    for p in range(4):
        R = image(ev[f'plate-{p}-reference.bmp'])[:, :, ::-1]      # BGR
        E = image(ev[f'plate-{p}-exposed.bmp'])[:, :, ::-1]
        pos = [[(int(x), int(y)) for y, x in zip(*np.where((R == c).all(2)))]
               for c in card['fiducial_bgr']]
        third = set(pos[2])
        for O in pos[0]:
            for A in pos[1]:
                u = (A[0] - O[0], A[1] - O[1])
                if (u[0] == 0) == (u[1] == 0):
                    continue
                for v in [(-u[1], u[0]), (u[1], -u[0])]:
                    if (O[0] + v[0], O[1] + v[1]) not in third:
                        continue
                    cell = lambda x, y: (O[0] + x*u[0] + y*v[0], O[1] + x*u[1] + y*v[1])
                    if not all(0 <= q < R.shape[0] for x in (1, 15) for y in (1, 15) for q in cell(x, y)):
                        continue
                    for c in range(3):
                        bits = ''
                        for y in range(1, 16):
                            for x in range(1, 16):
                                X, Y = cell(x, y)
                                ch = (x + 2*y + c) % 3
                                bits += str((E[Y, X, ch] ^ R[Y, X, ch]) & 1)
                        fr = bytes(int(bits[k:k+8], 2) for k in range(0, 208, 8))
                        if zlib.crc32(fr[:22]) == int.from_bytes(fr[22:], 'big') and fr[1] == 20:
                            frames.add((fr[0], fr[2:22]))
    parts = [[t for i, t in frames if i == k] for k in range(3)]
    return next(b''.join(c) for c in itertools.product(*parts)
                if zlib.crc32(b''.join(c)) == card['combined_crc32']).decode()


def note02(ev):                                           # star plate
    cat, pl = ev['catalog.json']['stars'], ev['plate.json']
    ids = [c[0] for c in cat]
    C = np.array([c[1] + 1j*c[2] for c in cat])
    D = np.array([a + 1j*b for a, b in pl['detected_stars']])
    F = np.array([a + 1j*b for a, b in pl['fiducials']])
    cand = [ids.index(s) for s in pl['possible_fiducial_ids']]
    lo, hi = pl['scale_bounds']
    tol = pl['matching_tolerance']
    best = (0, '')
    for Cc in (C, C.conj()):                              # direct, then mirrored
        K = Cc[cand]
        for a, b in itertools.permutations(cand, 2):
            z = (F[1] - F[0]) / (Cc[b] - Cc[a])
            if not lo*.99 <= abs(z) <= hi*1.01:
                continue
            dd = np.abs(z*K[None, :] + F[0] - z*Cc[a] - F[2:, None])
            if dd.min(1).max() > 12:
                continue
            fid = [a, b] + [cand[k] for k in dd.argmin(1)]
            if len(set(fid)) < 5:
                continue
            src, dst = Cc[fid], F.copy()
            for _ in range(4):                            # refine by least squares
                z, t = np.linalg.lstsq(np.c_[src, np.ones(len(src))], dst, rcond=None)[0]
                M = np.abs(z*Cc[:, None] + t - D[None, :])
                nn = M.argmin(0)
                good = M[nn, np.arange(len(D))] <= tol
                src, dst = np.r_[Cc[fid], Cc[nn[good]]], np.r_[F, D[good]]
            if np.abs(z*Cc[fid] + t - F).max() <= tol and good.sum() >= 20:
                stars = sorted({ids[k] for k in nn[good]} - {ids[k] for k in fid})
                ans = ','.join(stars) + '|' + ','.join(sorted(ids[k] for k in fid))
                best = max(best, (len(stars), ans))
    return best[1]


def note03(ev):                                           # two instruments
    cal, A, B = ev['calibration.json'], ev['instrument-a.json'], ev['instrument-b.json']
    perm = [int(np.argmax([sum(r['sensor_b'][k] == r['canonical'][i] for r in cal['feature_pairs'])
                           for i in range(8)])) for k in range(8)]
    q = cal['quantum']
    gains = [(g, b) for g in cal['gain_options']
             for b in range(cal['bias_bounds'][0], cal['bias_bounds'][1] + 1)
             if sum((g*r['level'] + b)//q*q != r['reading'] for r in cal['gain_calibration'])
             <= cal['gain_faults']]
    XA = np.array([[1] + r['features'] for r in A['rows']])
    yA = np.array([r['reading'] for r in A['rows']])
    XB = []
    for r in B['rows']:
        f = [0]*8
        for k in range(8):
            f[perm[k]] = r['features'][k]
        XB.append([1] + f)
    XB, yB = np.array(XB), np.array([r['reading'] for r in B['rows']])
    rng, models = random.Random(1), set()
    for _ in range(200000):
        s = rng.sample(range(len(yA)), 9)
        try:
            c = np.linalg.solve(XA[s], yA[s])
        except np.linalg.LinAlgError:
            continue
        ci = np.rint(c).astype(int)
        if np.abs(c - ci).max() < 1e-6 and np.abs(ci).max() <= 27:
            models.add(tuple(ci.tolist()))
    for m in models:
        c = np.array(m)
        badA = [A['rows'][i]['id'] for i in np.where(XA @ c != yA)[0]]
        for g, b in gains:
            badB = [B['rows'][i]['id'] for i in np.where((g*(XB @ c) + b)//q*q != yB)[0]]
            if len(badA) == A['bad_count'] and len(badB) == B['bad_count']:
                return (f"{','.join(map(str, m))}|{','.join(map(str, perm))}|{g},{b}|"
                        f"{','.join(sorted(badA + badB))}")


def note04(ev):                                           # 7x7 mural
    card = ev['mural-card.json']
    T = {k[len('tiles/'):-4]: image(v) for k, v in ev.items() if k.endswith('.ppm')}
    ids, n = sorted(T), len(T)

    def edges(a):                                         # T R B L, clockwise
        return [a[0, 1:23], a[1:23, 23], a[23, 22:0:-1], a[22:0:-1, 0]]
    E = np.array([[edges(np.rot90(T[i], -k)) for k in range(4)] for i in ids])
    dark = E.max(axis=(3, 4)) <= 6
    S = E.reshape(n*16, 22, 3)
    D = np.stack([np.abs(S - s[::-1]).sum((1, 2)) for s in S]).reshape(n, 4, 4, n, 4, 4)
    anchor, limit = ids.index(card['anchor']), card['threshold']

    def fits(i, k, pos):
        y, x = divmod(pos, 7)
        return all(dark[i, k, side] == out for side, out in enumerate((y == 0, x == 6, y == 6, x == 0)))
    C = [[(i, k) for i in range(n) for k in range(4) if fits(i, k, p) and (p or i == anchor)]
         for p in range(49)]
    grid, used = [None]*49, [False]*n

    def rec(pos):
        if pos == 49:
            return True
        y, x = divmod(pos, 7)
        for i, k in C[pos]:
            if used[i]:
                continue
            if x and D[grid[pos-1][0], grid[pos-1][1], 1, i, k, 3] > limit:
                continue
            if y and D[grid[pos-7][0], grid[pos-7][1], 2, i, k, 0] > limit:
                continue
            grid[pos], used[i] = (i, k), True
            if rec(pos + 1):
                return True
            used[i] = False
        return False
    assert rec(0)
    return ','.join(f'{ids[i]}:{k}' for i, k in grid)


def note05(ev):                                           # GF(2) affine encoder
    j = next(iter(ev.values()))
    tr, N = j['traces'], len(j['traces'])
    X = np.arange(1 << 20, dtype=np.uint32)
    Y = np.zeros_like(X)
    for bit in range(20):
        f = np.zeros(1 << 20, np.int32)
        for x, y in tr:
            f[x] += 1 - 2*((y >> bit) & 1)
        h = 1
        while h < 1 << 20:                                # Walsh-Hadamard transform
            g = f.reshape(-1, 2, h)
            a = g[:, 0].copy()
            g[:, 0] += g[:, 1]
            g[:, 1] = a - g[:, 1]
            h *= 2
        [mask] = np.where(np.abs(f) >= N - 2*j['max_faults_per_output_bit'])[0]
        v = X & np.uint32(mask)
        for s in (16, 8, 4, 2, 1):
            v ^= v >> s
        Y |= ((v & 1) ^ int(f[mask] < 0)) << bit
    inv = np.empty_like(X)
    inv[Y] = X
    return ','.join(f'{int(inv[y]):05x}' for y in j['capture'])


def note06(ev):                                           # survey frames
    ties, rg = ev['relative-control.json']['ties'], ev['beacon-ranges.json']
    maps = []
    for perm in itertools.permutations(range(3)):
        for sign in itertools.product([1, -1], repeat=3):
            M = np.zeros((3, 3), int)
            for i in range(3):
                M[i, perm[i]] = sign[i]
            maps += [s*M for s in (1, 2, 3)]
    cand = {}
    for Ma in maps:
        for Mb in maps:
            Nm = np.linalg.solve(Mb, Ma)
            cand[tuple(np.round(Nm*6).astype(int).ravel())] = Nm
    pairs = collections.defaultdict(list)
    for t in ties:
        pairs[t['a'], t['b']].append(t)
    rel = {}
    for key, ts in pairs.items():                         # b = N a + u
        A = np.array([t['a_local'] for t in ts])
        B = np.array([t['b_local'] for t in ts])
        for Nm in cand.values():
            u, c = np.unique(np.round((B - A @ Nm.T)*6).astype(int), axis=0, return_counts=True)
            if c.max() >= 10:
                assert key not in rel
                rel[key] = (Nm, u[c.argmax()]/6)
    T = {'F0': (np.eye(3), np.zeros(3))}
    for _ in range(5):
        for (a, b), (Nm, u) in rel.items():
            if a in T and b not in T:
                M = T[a][0] @ np.linalg.inv(Nm)
                T[b] = (M, T[a][1] - M @ u)
            elif b in T and a not in T:
                T[a] = (T[b][0] @ Nm, T[b][1] + T[b][0] @ u)
    glob = lambda f, v: T[f][0] @ v + T[f][1]
    bad_ties = [t['id'] for t in ties
                if np.abs(glob(t['a'], t['a_local']) - glob(t['b'], t['b_local'])).max() > 1e-6]
    S = rg['stations']
    P = np.array([glob(s['frame'], s['local']) for s in S])
    r = np.array([s['squared_range'] for s in S], float)
    lo, hi = rg['bounds']
    rng = np.random.default_rng(0)
    for _ in range(100000):                               # trilaterate from 4 stations
        i = rng.choice(len(S), 4, replace=False)
        A = 2*(P[i[1:]] - P[i[0]])
        b = (P[i[1:]]**2).sum(1) - (P[i[0]]**2).sum() - (r[i[1:]] - r[i[0]])
        try:
            x = np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            continue
        xi = np.rint(x)
        if np.abs(x - xi).max() > 1e-4 or xi.min() < lo or xi.max() > hi:
            continue
        miss = np.abs(((P - xi)**2).sum(1) - r) >= .5
        if (~miss).sum() == rg['genuine_ranges']:
            break
    else:
        raise ValueError('beacon not found')
    return (f"{','.join(str(int(v)) for v in xi)}|{','.join(sorted(bad_ties))}|"
            f"{','.join(sorted(S[k]['id'] for k in np.where(miss)[0]))}")


def note07(ev):                                           # coded shards, GF(257)
    p = ev['rack-card.json']['field']
    groups = collections.defaultdict(list)
    for name, b in ev.items():
        if name.endswith('.bin'):
            groups[b[:10]].append((b[10], struct.unpack('>20H', b[11:]), name[len('shards/'):-4]))

    def interpolate(xs, ys):
        n = len(xs)
        M = [[pow(x, i, p) for i in range(n)] + [y] for x, y in zip(xs, ys)]
        for c in range(n):
            r = next(r for r in range(c, n) if M[r][c])
            M[c], M[r] = M[r], M[c]
            iv = pow(M[c][c], -1, p)
            M[c] = [v*iv % p for v in M[c]]
            for r in range(n):
                if r != c and M[r][c]:
                    f = M[r][c]
                    M[r] = [(a - f*b) % p for a, b in zip(M[r], M[c])]
        return [M[i][n] for i in range(n)]
    value = lambda cf, x: sum(c*pow(x, i, p) for i, c in enumerate(cf)) % p
    chunks, bad = {}, []
    for shards in groups.values():
        for pair in itertools.combinations(range(len(shards)), 2):
            good = [s for i, s in enumerate(shards) if i not in pair]
            xs = [s[0] for s in good[:8]]
            first = interpolate(xs, [s[1][0] for s in good[:8]])
            if any(value(first, s[0]) != s[1][0] for s in good[8:]):
                continue
            cols = [interpolate(xs, [s[1][c] for s in good[:8]]) for c in range(20)]
            if all(value(cols[c], s[0]) == s[1][c] for c in range(20) for s in good[8:]):
                break
        else:
            raise ValueError('no consistent subset')
        data = bytes(cols[c][r] for r in range(8) for c in range(20))
        idx, size = data[0], data[1]
        assert zlib.crc32(data[:2+size]).to_bytes(4, 'big') == data[2+size:6+size]
        chunks[idx] = data[2:2+size]
        bad += [shards[i][2] for i in pair]
    return b''.join(chunks[i] for i in sorted(chunks)).decode() + '|' + ','.join(sorted(bad))


def note08(ev):                                           # 6x6 grid, bad readings
    j = next(iter(ev.values()))
    M = j['measurements']
    A = np.array([m['mask'] for m in M])
    b = np.array([m['reading'] for m in M])
    n, m = 36, len(M)
    hi, lo = 3*np.clip(A, 0, None).sum(1), 3*np.clip(A, None, 0).sum(1)
    R = np.zeros((12, n + m))
    for i in range(6):
        R[i, 6*i:6*i+6] = 1
        R[6+i, i:36:6] = 1
    totals = j['row_totals'] + j['column_totals']
    res = milp(np.r_[np.zeros(n), np.ones(m)],
               constraints=[LinearConstraint(np.hstack([A, -np.diag(hi - b)]), -np.inf, b),
                            LinearConstraint(np.hstack([A, np.diag(b - lo)]), b, np.inf),
                            LinearConstraint(R, totals, totals)],
               integrality=np.ones(n + m),
               bounds=Bounds(0, np.r_[3*np.ones(n), np.ones(m)]))
    x = np.rint(res.x[:n]).astype(int)
    return ''.join(map(str, x)) + '|' + ','.join(sorted(M[i]['id'] for i in np.where(A @ x != b)[0]))


def note09(ev):                                           # one interaction term
    j = next(iter(ev.values()))
    R = j['rows']
    F = np.array([r['features'] for r in R])
    y = np.array([r['output'] for r in R])
    rng = random.Random(0)
    for a, b in itertools.combinations(range(6), 2):
        X = np.c_[np.ones(len(R)), F, F[:, a]*F[:, b]]
        for _ in range(3000):
            s = rng.sample(range(len(R)), 8)
            try:
                c = np.linalg.solve(X[s], y[s])
            except np.linalg.LinAlgError:
                continue
            ci = np.rint(c).astype(int)
            if np.abs(c - ci).max() < 1e-5 and np.abs(ci).max() <= j['bound'] and ci[7]:
                bad = np.where(X @ ci != y)[0]
                if len(bad) == j['corrupt_rows']:
                    return (f"{a},{b}|{','.join(map(str, ci))}|"
                            f"{','.join(sorted(R[i]['id'] for i in bad))}")


def note10(ev):                                           # two registries
    L, right = ev['left-register.json']['records'], ev['right-register.json']
    R = right['records']
    A = np.array([c[0] for c in right['calibration']])
    B = np.array([c[1] for c in right['calibration']])
    LS = np.array([r['signature'] for r in L])
    RS = np.array([r['signature'] for r in R])
    cols = []
    for k in range(5):
        (offset, _), i, s = max(((collections.Counter((B[:, k] - s*A[:, i]).tolist()).most_common(1)[0], i, s)
                                 for i in range(5) for s in (1, -1)), key=lambda t: t[0][1])
        cols.append(s*LS[:, i] + offset)
    score = (np.stack(cols, 1)[:, None, :] == RS[None]).sum(2)
    rows, match = linear_sum_assignment(-score)
    return ','.join(f'{x}:{y}' for x, y in sorted((L[i]['id'], R[j]['id']) for i, j in zip(rows, match)))


def note11(ev):                                           # 11 instruments, 11 sites
    j = next(iter(ev.values()))
    P, W, D = j['placement'], j['interaction'], j['distance']
    n = len(P)
    best = [float('inf'), None]
    where = [None]*n

    def rec(i, cost, free):
        if i == n:
            if cost < best[0]:
                best[:] = cost, where[:]
            return
        # lower bound: each unplaced instrument takes its cheapest free site
        bound = cost
        for k in range(i, n):
            options = [P[k][s] + sum(W[k][h]*D[s][where[h]] for h in range(i))
                       for s in free if P[k][s] is not None]
            if not options:
                return
            bound += min(options)
        if bound >= best[0]:
            return
        for s in free:
            if P[i][s] is not None:
                where[i] = s
                rec(i + 1, cost + P[i][s] + sum(W[i][h]*D[s][where[h]] for h in range(i)),
                    [t for t in free if t != s])
    rec(0, 0, list(range(n)))
    return ','.join(map(str, best[1])) + f'|{best[0]}'


def note12(ev):                                           # point clouds
    j = next(iter(ev.values()))
    G = np.array(j['global'])
    out = []
    for scan in sorted(j['scans'], key=lambda s: s['id']):
        L = np.array(scan['points'])
        for perm in itertools.permutations(range(3)):
            for sign in itertools.product([1, -1], repeat=3):
                d = (G[:, None, :] - (L[:, list(perm)]*sign)[None]).reshape(-1, 3)
                u, c = np.unique(d, axis=0, return_counts=True)
                if c.max() >= j['matching_points']:
                    out.append(scan['id'] + ':' + ','.join(map(str, [*perm, *sign, *u[c.argmax()]])))
    assert len(out) == len(j['scans'])
    return ';'.join(out)


def note13(ev):                                           # masked rows
    j = next(iter(ev.values()))
    img = {}
    for y, px, m in j['rows']:
        v = [p ^ (m ^ 17) for p in px]
        img[y] = v[::-1] if y % 2 else v
    flat = [p for y in range(len(img)) for p in img[y]]
    return ''.join(j['alphabet'][flat[i]] for i in j['indices'])


def note14(ev):                                           # calibration film
    card = ev['card.json']
    film = image(ev['film.ppm'])
    value = {v: c['nibble'] for c in card['calibration'] for v in c['samples']}
    nib = []
    for y, row in enumerate(film):
        symbols = [value[int(v)] for v in row[:, 0]]
        s = card['row_left_shifts'][y] % len(symbols)
        nib += symbols[-s:] + symbols[:-s]
    data = bytes(nib[i] << 4 | nib[i+1] for i in range(0, len(nib), 2))[:card['size']]
    assert hashlib.sha256(data).hexdigest() == card['archive_sha256']
    return data[256:304].decode()


def note15(ev):                                           # shifted scanlines
    j = next(iter(ev.values()))
    w, out = j['width'], ''
    for ref, scan, _decoy in j['scans']:
        miss = [sum(scan[i] != ref[(i + k) % w] for i in range(w)) for k in range(w)]
        k = min(range(w), key=miss.__getitem__)
        assert miss[k] == 15
        out += j['alphabet'][k - 1]
    return out


def note16(ev):                                           # RGB parity bits
    j = next(iter(ev.values()))
    d, w = base64.b64decode(j['rgb']), j['width']
    bits = ''.join(str((d[3*(y*w+x)] ^ d[3*(y*w+x)+1] ^ d[3*(y*w+x)+2]) & 1) for x, y in j['fiducials'])
    return bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8)).decode()


def note17(ev):                                           # merge tree
    j = next(iter(ev.values()))
    seen = collections.defaultdict(list)
    for a, b, h in j['replicates']:
        seen[frozenset((a, b))].append(h)
    height = {k: collections.Counter(v).most_common(1)[0][0] for k, v in seen.items()}
    cluster = {leaf: {leaf} for leaf in j['leaves']}
    out = []
    for h in sorted(set(height.values())):
        a, b = next(k for k, v in height.items() if v == h)
        union = cluster[a] | cluster[b]
        for x in union:
            cluster[x] = union
        out.append(f"{h}:{','.join(sorted(union))}")
    return ';'.join(out)


def note18(ev):                                           # exact cover
    j = next(iter(ev.values()))
    holes = {tuple(h) for h in j['holes']}
    board = {(x, y) for x in range(j['width']) for y in range(j['height'])} - holes
    anchor = {k: tuple(v) for k, v in j['anchors'].items()}
    places = []
    for key, cells in j['pieces'].items():
        seen = set()
        for t in range(8):
            v = [(-x if t & 1 else x, -y if t & 2 else y) for x, y in cells]
            if t & 4:
                v = [(y, x) for x, y in v]
            for ax, ay in v:
                s = frozenset((anchor[key][0] + x - ax, anchor[key][1] + y - ay) for x, y in v)
                others = set(anchor.values()) - {anchor[key]}
                if s <= board and not s & others and s not in seen:
                    seen.add(s)
                    places.append((key, s))
    cols = {('c', c): set() for c in board}
    cols.update({('p', k): set() for k in j['pieces']})
    items = []
    for i, (key, s) in enumerate(places):
        items.append([('p', key)] + [('c', c) for c in s])
        for q in items[i]:
            cols[q].add(i)

    def rec(cols, chosen):
        if not cols:
            return chosen
        c = min(cols, key=lambda q: len(cols[q]))
        for i in cols[c]:
            gone = set().union(*(cols[q] for q in items[i]))
            found = rec({q: v - gone for q, v in cols.items() if q not in items[i]}, chosen + [i])
            if found:
                return found
    m = dict(places[i] for i in rec(cols, []))
    return '|'.join(f"{k}:{','.join(f'{x}.{y}' for x, y in sorted(m[k], key=lambda c: (c[1], c[0])))}"
                    for k in sorted(m))


def note19(ev):                                           # phase mesh
    j = next(iter(ev.values()))
    p, nodes, R = j['modulus'], j['nodes'], j['readings']
    root, value = j['anchor']
    near = collections.defaultdict(list)
    for r in R:
        near[r['b']].append((r['a'], r['delta']))
        near[r['a']].append((r['b'], -r['delta']))
    phase = {root: value}
    for other, d in near[root]:
        phase[other] = (value - d) % p
    for _ in range(30):
        for n in nodes:
            if n != root:
                phase[n] = collections.Counter((phase[o] + d) % p for o, d in near[n]
                                               if o in phase).most_common(1)[0][0]
        bad = sorted(r['id'] for r in R if (phase[r['b']] - phase[r['a']] - r['delta']) % p)
        if len(bad) == j['faults']:
            return ','.join(str(phase[n]) for n in nodes) + '|' + ','.join(bad)


def note20(ev):                                           # damaged inscriptions
    j = next(iter(ev.values()))
    abc, size = j['alphabet'], j['original_length']

    def distance(a, b):
        row = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            new = [i]
            for k, y in enumerate(b, 1):
                new.append(min(new[-1] + 1, row[k] + 1, row[k-1] + (x != y)))
            row = new
        return row[-1]
    out = {}
    for rec in j['records']:
        for c in rec['copies']:
            if len(c) == size + 1:                        # undo the indel ...
                base = {c[:i] + c[i+1:] for i in range(len(c))}
            else:
                base = {c[:i] + a + c[i:] for i in range(len(c) + 1) for a in abc}
            found = set()
            for s in base:                                # ... then the substitution
                for i in range(size):
                    for a in abc:
                        t = s[:i] + a + s[i+1:]
                        if (zlib.crc32(t.encode()) == rec['crc32'] and set(t) <= set(abc)
                                and all(distance(t, x) <= 2 for x in rec['copies'])):
                            found.add(t)
            if found:
                break
        assert len(found) == 1
        out[rec['index']] = found.pop()
    return ''.join(out[i] for i in sorted(out))


def evidence(plain):
    ev = {}
    for e in json.loads(plain)['evidence']:
        ev[e['name']] = base64.b64decode(e['base64']) if 'base64' in e else e['json']
    return ev


def main(path):
    meta = load(path)
    key = token_from_photos(path, meta)
    print('token =', key)
    for n in range(1, 21):
        plain = decrypt(meta['notebook'], n, key)         # also verifies the previous answer
        key = globals()[f'note{n:02d}'](evidence(plain))
        print(f'note {n:2d}: {key if len(key) <= 56 else key[:53] + "..."}', flush=True)
    print('FLAG:', decrypt(meta['notebook'], 21, key).decode())


if __name__ == '__main__':
    main(sys.argv[1])
