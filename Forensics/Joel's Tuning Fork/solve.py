#!/usr/bin/env python3
"""Joel's Tuning Fork: WAV file in, flag out.  Usage: python -I solve.py <file.wav>   (needs numpy)"""
import base64, collections, hashlib, hmac, io, itertools, json, random, struct, sys, wave, zlib

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

P = 257


def pcm(b):
    return np.frombuffer(b, '<i2').astype(float)


def solve_mod(A, B):
    """Solve A X = B over F257 (B is a list of rows). Returns None if A is singular."""
    n = len(A[0])
    M = [list(a) + list(b) for a, b in zip(A, B)]
    for c in range(n):
        piv = next((r for r in range(c, len(M)) if M[r][c] % P), None)
        if piv is None:
            return None
        M[c], M[piv] = M[piv], M[c]
        iv = pow(M[c][c], -1, P)
        M[c] = [v * iv % P for v in M[c]]
        for r in range(len(M)):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [(x - f * y) % P for x, y in zip(M[r], M[c])]
    return [M[i][n:] for i in range(n)]


def checked(data, want):
    assert hashlib.sha256(data).hexdigest() == want, 'hash mismatch'
    return data


# ---------------------------------------------------------------- audio stage
def token_from_audio(raw, cfg):
    y = pcm(raw[44:44 + 26208])
    h = y[:5] / 100
    print('channel filter  =', [int(v) for v in h])

    def unfilter(seg):
        x = np.zeros_like(seg)
        for t in range(len(seg)):
            x[t] = (seg[t] - sum(h[d] * x[t - d] for d in range(1, 5) if t >= d)) / h[0]
        return x

    def template(mode, k, t):
        s, c, w = np.sin, np.cos, 2 * np.pi * t
        if mode == 'two-tone':  return (s((3 + k // 4) * w) + c((8 + k % 4) * w)) / 2
        if mode == 'phase':     return c(5 * w + np.pi * k / 8)
        if mode == 'chirp':     return s(2 * np.pi * (2 * t + (k + 2) * t * t / 2))
        if mode == 'position':  return np.where(np.floor(16 * t) == k, 1.0, -0.15)
        if mode == 'amplitude': return (k - 7.5) / 8 * s(4 * w)
        return sum((1 if k >> j & 1 else -1) * s((j + 2) * w) for j in range(4)) / 4

    token = b''
    for b in cfg['bursts']:
        x = unfilter(y[b['frame_start']:b['frame_start'] + b['frame_count']])
        N = b['symbol_samples']
        t = np.arange(N) / N
        ks = [min(range(16), key=lambda k: np.sum((x[i:i + N] - 1200 * template(b['mode'], k, t)) ** 2))
              for i in range(0, len(x), N)]
        a, c = next((a, c) for a in range(1, 16, 2) for c in range(16)
                    if all((a * o + c) % 16 == k for o, k in zip(b['known_prefix'], ks)))
        inv = {(a * o + c) % 16: o for o in range(16)}
        n = [inv[k] for k in ks[3:]]
        token += bytes(n[i] << 4 | n[i + 1] for i in range(0, len(n), 2))
    return token.hex()


# ---------------------------------------------------------------- the 18 notes
def n1(e):
    r = e['receiver.json']
    x = pcm(e['capture.i16'])
    nbits = 520
    lengths = np.array([3 + (i % 19 == 0) for i in range(1, nbits * 31 + 1)])
    edges, cs = np.r_[0, np.cumsum(lengths)], np.r_[0, np.cumsum(x)]
    sync = np.array([1 if c == '1' else -1 for c in r['sync']])

    def despread(s, code, n):
        end = s + edges[:n * 31 + 1]
        if end[-1] > len(x):
            return None
        return (cs[end[1:]] - cs[end[:-1]]).reshape(n, 31) @ code

    res = []
    for ci, code in enumerate(r['chip_candidates']):
        for s in range(513):
            d = despread(s, np.array(code), 16)
            if d is not None:
                res.append((abs(d @ sync), ci, s, np.sign(d @ sync)))
    for _, ci, s, pol in sorted(res, reverse=True):
        d = despread(s, np.array(r['chip_candidates'][ci]), nbits)
        if d is None:
            continue
        nib = []
        for w in (d * pol > 0).astype(int)[16:].reshape(7, 72).T.tolist():
            syn = 0
            for i in range(7):
                syn ^= (i + 1) * w[i]
            if syn:
                w[syn - 1] ^= 1
            nib.append(w[2] << 3 | w[4] << 2 | w[5] << 1 | w[6])
        by = bytes(nib[i] << 4 | nib[i + 1] for i in range(0, 72, 2))
        if zlib.crc32(by[:32]).to_bytes(4, 'big') == by[32:]:
            return by[:32].decode()


def n2(e):
    c, r = e['impulse-calibration.json'], e['shuffled-ring.json']
    X = np.array([t[0] + [1] for t in c['trials']], float)
    y = np.array([t[1] for t in c['trials']], float)
    rng = random.Random(1)
    while True:
        ix = rng.sample(range(len(y)), 10)
        w = np.r_[1, np.round(np.linalg.lstsq(X[ix, 1:], y[ix] - X[ix, 0], rcond=None)[0])]
        if np.sum(X @ w == y) >= len(y) - 9:
            break
    w = [int(v) for v in w]
    S = r['samples']
    for rot in range(len(S)):
        hist, msg = list(r['history_oldest_first']), []
        for v in S[rot:] + S[:rot]:
            x = v - w[9] - sum(w[i] * hist[-i] for i in range(1, 9))
            if not 32 <= x < 127:
                break
            hist.append(x)
            msg.append(x)
        else:
            return bytes(msg).decode() + '|' + ','.join(map(str, w))


def n3(e):
    c = e['terminal-card.json']

    def read(b):
        w = wave.open(io.BytesIO(b))
        return pcm(w.readframes(w.getnframes()))

    train, rec = read(e['training.wav']), read(e['recording.wav'])
    cand, alpha = c['nominal_frequency_candidates'], c['alphabet']
    freqs = np.array(cand) / (len(train) / 32 / 640)

    def energy(seg):
        t = np.arange(len(seg)) / 8000
        return np.abs(np.exp(-2j * np.pi * np.outer(freqs, t)) @ seg) / len(seg)

    book = {}
    for i, sym in enumerate(c['training_symbols']):
        top = np.argsort(energy(train[i * 624:(i + 1) * 624]))[::-1][:2]
        book[sym] = sorted(cand[j] for j in top)
    pairs = [book[a] for a in alpha]
    index = {v: i for i, v in enumerate(cand)}

    def scores(seg):
        E = energy(seg)
        return np.array([E[index[a]] + E[index[b]] for a, b in pairs])

    def layout(start, short, long_, first):
        out, pos = [], start
        for i in range(77):
            L = (short, long_)[(i + first) % 2]
            out.append((pos, pos + L))
            pos += L
        return out

    res = []
    for d in c['actual_duration_delta_candidates']:
        for short, long_ in ((624, 624 + d), (624 - d, 624), (624 - d // 2, 624 - d // 2 + d),
                             (624 - (d + 1) // 2, 624 - (d + 1) // 2 + d)):
            for first in (0, 1):
                for start in range(0, 601, 8):
                    lay = layout(start, short, long_, first)
                    if lay[-1][1] <= len(rec):
                        v = sum(scores(rec[a:b])[alpha.index(ch)] for (a, b), ch in zip(lay, c['sync']))
                        res.append((v, short, long_, first, start))
    for _, short, long_, first, start in sorted(res, reverse=True)[:200]:
        for st in range(max(0, start - 8), start + 9):
            lay = layout(st, short, long_, first)
            if lay[-1][1] > len(rec):
                continue
            text = ''.join(alpha[int(np.argmax(scores(rec[a:b])))] for a, b in lay)
            msg, crc = text[6:70], 0
            for ch in text[70:]:
                crc = crc * 32 + alpha.index(ch)
            if text[:6] == c['sync'] and crc == zlib.crc32(msg.encode()):
                return msg + '|' + ','.join(f'{a}/{b}' for a, b in pairs)


def hamming_word(n):
    d = [n >> 3 & 1, n >> 2 & 1, n >> 1 & 1, n & 1]
    return [d[0] ^ d[1] ^ d[3], d[0] ^ d[2] ^ d[3], d[0], d[1] ^ d[2] ^ d[3], d[1], d[2], d[3]]


def n4(e):
    cap, cal = e['capture.json'], e['codebook-calibration.json']
    C = np.array([hamming_word(n) for n, _ in cal['training']])
    O = np.array([o for _, o in cal['training']])
    best = [max((int(np.sum((C[:, i] ^ p) == O[:, j])), i, p) for i in range(7) for p in (0, 1)) for j in range(7)]
    perm, pol = [b[1] for b in best], [b[2] for b in best]
    W = cap['word_count']
    bits = np.array([int(b) for b in cap['bits']])
    tags = {d['tag']: d['actual_plane'] for d in cal['plane_tags']}
    obs = np.zeros((W, 7), int)
    for k, t in enumerate(cap['planes']):
        obs[:, tags[t]] = bits[k * W:(k + 1) * W]
    nib = []
    for row in obs.tolist():
        w = [0] * 7
        for j in range(7):
            w[perm[j]] = row[j] ^ pol[j]
        s = 0
        for i in range(7):
            s ^= (i + 1) * w[i]
        if s:
            w[s - 1] ^= 1
        nib.append(w[2] * 8 + w[4] * 4 + w[5] * 2 + w[6])
    by = bytes(nib[i] * 16 + nib[i + 1] for i in range(0, W, 2))
    assert zlib.crc32(by[:-4]).to_bytes(4, 'big') == by[-4:]
    return by[:-4].decode() + '|' + ','.join(map(str, perm)) + '|' + ''.join(map(str, pol))


def n5(e):
    d = e['samples.json']
    R = d['rows']
    X = np.array([[1] + r['features'] for r in R], float)
    y = np.array([r['output'] for r in R], float)
    rng = random.Random(0)
    pairs = list(itertools.combinations(range(6), 2))
    models = [np.c_[X, X[:, i + 1] * X[:, j + 1]] for i, j in pairs]
    for _ in range(20000):
        ix = rng.sample(range(len(R)), 10)
        for (i, j), M in zip(pairs, models):
            w = np.round(np.linalg.lstsq(M[ix], y[ix], rcond=None)[0])
            bad = np.flatnonzero(M @ w != y)
            if len(bad) == 14 and np.all(np.abs(w) <= d['bound']) and w[7] != 0:
                return (f'{i},{j}|' + ','.join(str(int(v)) for v in w) + '|'
                        + ','.join(sorted(R[b]['id'] for b in bad)))


def n6(e):
    cap, known = e['capture.json'], e['known-experiments.json']

    def par(x):
        return bin(x).count('1') & 1

    masks, pols = [], []
    for c in range(3):
        sc = []
        for m in range(1, 32):
            for p in (0, 1):
                hits = 0
                for tr in known['training']:
                    h = 0
                    for i, b in enumerate(tr['input']):
                        x = (h << 1) | int(b)
                        h = x & 15
                        hits += (par(x & m) ^ p) == int(tr['output'][3 * i + c])
                sc.append((hits, m, p))
        _, m, p = max(sc)
        masks.append(m)
        pols.append(p)
    enc = [int(b) for b in cap['encoded']]
    cost, back = [0] + [10 ** 9] * 15, []
    for t in range(len(enc) // 3):
        new, bp = [10 ** 9] * 16, [None] * 16
        for h in range(16):
            for b in (0, 1):
                x = (h << 1) | b
                v = cost[h] + sum((par(x & masks[c]) ^ pols[c]) != enc[3 * t + c] for c in range(3))
                if v < new[x & 15]:
                    new[x & 15], bp[x & 15] = v, (h, b)
        cost = new
        back.append(bp)
    s, bits = 0, []
    for bp in back[::-1]:
        s, b = bp[s]
        bits.append(b)
    bits = bits[::-1][:-4]
    by = bytes(int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))
    assert zlib.crc32(by[:-4]).to_bytes(4, 'big') == by[-4:]
    return by[:-4].decode() + '|' + ','.join(map(str, masks)) + '|' + ''.join(map(str, pols))


def n7(e):
    o = e['observations.json']
    probes = o['probes']
    rng = random.Random(0)
    while True:
        ix = rng.sample(range(30), 7)
        S = solve_mod([probes[i][0] + [1] for i in ix], [probes[i][1] for i in ix])
        if S is None:
            continue
        errs = [sum(sum((x + [1])[i] * S[i][j] for i in range(7)) % P != y[j] for j in range(6))
                for x, y in probes]
        if sum(errs) <= 8 and max(errs) <= 1:
            break
    out = []
    for y in o['target']:
        sol = solve_mod([[S[i][j] for i in range(6)] for j in range(6)], [[(y[j] - S[6][j]) % P] for j in range(6)])
        out += [r[0] for r in sol]
    return checked(bytes(v % 256 for v in out).rstrip(b'\0'), o['answer_sha256']).decode()


def n8(e):
    o = e['observations.json']
    probes, N = o['probes'], 17

    def circ(x):
        return [[x[(n - k) % N] for k in range(N)] for n in range(N)]

    def apply(k, x):
        return [sum(k[j] * x[(n - j) % N] for j in range(N)) % P for n in range(N)]

    for x, y in probes:
        s = solve_mod(circ(x), [[v] for v in y])
        if s:
            k = [r[0] for r in s]
            if all(apply(k, a) == b for a, b in probes):
                break
    out = []
    for y in o['target']:
        out += [r[0] for r in solve_mod(circ(k), [[v] for v in y])]
    return checked(bytes(v % 256 for v in out).rstrip(b'\0'), o['answer_sha256']).decode()


def n9(e):
    o = e['observations.json']
    blocks = [(m[i:i + 7], c[i:i + 7]) for m, c in o['probes'] for i in range(0, len(m), 7)]
    perm, sub = [], {}
    for j in range(7):
        sc = []
        for i in range(7):
            cnt = collections.defaultdict(collections.Counter)
            for m, c in blocks:
                cnt[m[i]][c[j]] += 1
            sc.append((sum(max(v.values()) for v in cnt.values()), i,
                       {k: v.most_common(1)[0][0] for k, v in cnt.items()}))
        _, i, table = max(sc, key=lambda t: t[0])
        perm.append(i)
        sub.update(table)
    inv = {v: k for k, v in sub.items()}
    target = o['target'] if isinstance(o['target'], list) else [o['target']]
    out = ''
    for t in target:
        for i in range(0, len(t), 7):
            c, m = t[i:i + 7], ['?'] * 7
            for j in range(len(c)):
                m[perm[j]] = inv.get(c[j], '?')
            out += ''.join(m)
    for s in (out, out.rstrip('\0'), out[:32], out[:64]):
        if hashlib.sha256(s.encode()).hexdigest() == o['answer_sha256']:
            return s


def n10(e):
    o = e['observations.json']
    probes = np.array(o['probes'], dtype=np.uint64)
    shifts = np.arange(32, dtype=np.uint64)
    X, Y = (probes[:, :1] >> shifts) & 1, (probes[:, 1:] >> shifts) & 1
    best = [max((int(np.sum((X[:, i] ^ m) == Y[:, j])), i, m) for i in range(32) for m in (0, 1)) for j in range(32)]

    def inv(c):
        return sum((((c >> j) & 1) ^ best[j][2]) << best[j][1] for j in range(32))

    words = np.array(o['target']).flatten().tolist()
    return checked(b''.join(struct.pack('<I', inv(c)) for c in words).rstrip(b'\0'), o['answer_sha256']).decode()


def n11(e):
    c = e['card.json']
    cal = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in c['calibration']]
    lanes = [e[f'lanes/{i}.bin'] for i in range(8)]
    out = bytearray(8 * len(lanes[0]))
    for j in range(8):
        _, i, k = max((sum((a[i] ^ k) == b[j] for a, b in cal), i, k) for i in range(8) for k in range(256))
        for w in range(len(lanes[0])):
            out[8 * w + i] = lanes[j][w] ^ k
    return checked(bytes(out[:c['size']]), c['archive_sha256'])[256:304].decode()


def n12(e):
    c, records = e['card.json'], e['records.json']
    std, table = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567', {}
    for x in c['examples']:
        s = base64.b32encode(bytes.fromhex(x['raw'])).decode().rstrip('=')
        table.update(zip(x['encoded'], s))
    good = {r['order']: r['content'] for r in records if zlib.crc32(r['content'].encode()) == r['crc32']}
    enc = ''.join(good[k] for k in sorted(good))
    missing = sorted(set(enc) - set(table))
    for extra in itertools.permutations(sorted(set(std) - set(table.values())), len(missing)):
        m = {**table, **dict(zip(missing, extra))}
        s = ''.join(m[ch] for ch in enc)
        d = base64.b32decode(s + '=' * (-len(s) % 8))
        if hashlib.sha256(d).hexdigest() == c['archive_sha256']:
            return d[256:304].decode()


def n13(e):
    o = e['observations.json']
    t = np.arange(48)

    def increments(x):
        ph = np.angle(np.array(x, float).reshape(-1, 48) @ np.exp(-2j * np.pi * 5 * t / 48))
        return np.round(np.diff(ph) / (np.pi / 2)).astype(int) % 4

    p, text = increments(o['pilot']), o['pilot_text']
    for off in (0, 1):
        m = {}
        if all(m.setdefault(int(a), b) == b for a, b in zip(p, text[off:])) and len(set(m.values())) == 4:
            break
    s = ''.join(m[int(a)] for a in increments(o['target']))
    by = bytes(int(s[i:i + 4], 4) for i in range(0, len(s) // 4 * 4, 4))
    for cand in (by, by.rstrip(b'\0')):
        if hashlib.sha256(cand).hexdigest() == o['answer_sha256']:
            return cand.decode()


def n14(e):
    o = e['observations.json']
    pilot, rec = np.array(o['pilot'], float), np.array(o['recording'], float)

    def costs(x, L, s):
        n = np.arange(L)
        ph = 2 * np.pi * (14 * n / L + s * n * n / (2 * L * L))
        Q, _ = np.linalg.qr(np.c_[np.cos(ph), np.sin(ph)])
        W = sliding_window_view(x, L)
        c = W @ Q
        return (W * W).sum(1) - (c * c).sum(1)

    N = len(pilot)
    C = np.full((19, 33, N), np.inf)
    for a, L in enumerate(range(79, 98)):
        for b, s in enumerate(range(-16, 17)):
            C[a, b, :N - L + 1] = costs(pilot, L, s)
    minc, arg = C.min(1), C.argmin(1)
    D, B = np.full((33, N + 1), np.inf), {}
    D[0, 0] = 0
    for k in range(32):
        for a, L in enumerate(range(79, 98)):
            v = D[k, :N - L + 1] + minc[a, :N - L + 1]
            idx = np.flatnonzero(v < D[k + 1, L:])
            D[k + 1, L:][idx] = v[idx]
            for i in idx:
                B[(k + 1, i + L)] = a
    pos, syms = N, []
    for k in range(32, 0, -1):
        a = B[(k, pos)]
        pos -= 79 + a
        syms.append((79 + a, int(arg[a, pos]) - 16))
    syms = syms[::-1]
    N = len(rec)
    C = [costs(rec, L, s) for L, s in syms]
    D, B = np.full(N + 1, np.inf), [None] * (N + 1)
    D[0] = 0
    for i in range(N):
        if np.isfinite(D[i]):
            for j, (L, s) in enumerate(syms):
                if i + L <= N and D[i] + C[j][i] < D[i + L]:
                    D[i + L], B[i + L] = D[i] + C[j][i], j
    pos, out = N, ''
    while pos:
        out += o['alphabet'][B[pos]]
        pos -= syms[B[pos]][0]
    return checked(out[::-1].encode(), o['answer_sha256']).decode()


def n15(e):
    card = e['directory-card.json']
    blocks = set()
    for name, b in e.items():
        if not name.startswith('fragments'):
            continue
        for rev in 'AB':
            if rev == 'A':
                par, ordn, ln, crc = struct.unpack('<BBHI', b[:8])
            else:
                crc, ordn, par, ln = struct.unpack('>IBBH', b[:8])
            if ln != len(b) - 8 or ln % 2:
                continue
            d = bytes(x ^ ((par ^ (ordn * 29)) & 255) for x in b[8:])
            pairs = [(d[i], d[i + 1]) if rev == 'A' else (d[i + 1], d[i]) for i in range(0, len(d), 2)]
            if any(count == 0 for count, _ in pairs):
                continue
            prev, pt = 0, bytearray()
            for x in b''.join(bytes([v]) * count for count, v in pairs):
                prev ^= x
                pt.append(prev)
            if zlib.crc32(bytes(pt)) == crc:
                blocks.add((par, ordn, crc, bytes(pt)))
    blocks, N = sorted(blocks), card['blocks']

    def back(chain):
        i = N - len(chain)
        if i == 0:
            s = b''.join(c[3] for c in chain)
            ok = chain[0][0] == 0 and hashlib.sha256(s).hexdigest() == card['archive_sha256']
            return s if ok else None
        for b in blocks:
            if b[1] == (i - 1) % 8 and (b[2] & 255) == chain[0][0]:
                r = back([b] + chain)
                if r is not None:
                    return r

    for t in blocks:
        if t[2] == card['terminal_crc32'] and t[1] == (N - 1) % 8:
            s = back([t])
            if s is not None:
                return s.decode()


def n16(e):
    t = e['telegraph.json']
    tx = [int(c) for c in t['transmitted_bits']]
    n = len(tx)
    cands = [[(s, l) for l in t['burst_lengths'] for s in range(a, b - l + 1)] for a, b in t['burst_windows']]
    missing = [k for k, v in t['partial_lengths'].items() if v is None]
    for perm in itertools.permutations(t['erased_length_multiset']):
        L = {**t['partial_lengths'], **dict(zip(missing, perm))}
        code, prev, table = 0, 0, {}
        for ln, ch in sorted((v, k) for k, v in L.items()):
            code <<= ln - prev
            prev = ln
            table[(ln, code)] = ch
            code += 1
        if any(c >= 1 << ln for ln, c in table):
            continue
        for a, b in itertools.product(*cands):
            x = tx[:]
            for s, ln in (a, b):
                for i in range(s, s + ln):
                    x[i] ^= 1
            bits, p = [0] * n, 0
            for lane in range(4):
                for i in range(lane, n, 4):
                    bits[i] = x[p]
                    p += 1
            out, c, ln = '', 0, 0
            for bit in bits:
                c, ln = c * 2 + bit, ln + 1
                if (ln, c) in table:
                    out, c, ln = out + table[(ln, c)], 0, 0
                elif ln > 7:
                    break
            if ln == 0 and len(out) == t['plaintext_length'] and zlib.crc32(out.encode()) == t['crc32']:
                return f'{out}|{a[0]}:{a[1]},{b[0]}:{b[1]}|' + ','.join(f'{k}:{L[k]}' for k in sorted(missing))


def n17(e):
    groups = collections.defaultdict(list)
    for name, b in e.items():
        if name.startswith('shards'):
            groups[b[:10]].append((name[7:-4], b[10], struct.unpack('>20H', b[11:])))
    rng, bad, frames = random.Random(0), [], {}
    for shards in groups.values():
        while True:
            pick = rng.sample(shards, 8)
            co = solve_mod([[pow(x, i, P) for i in range(8)] for _, x, _ in pick], [v for _, _, v in pick])
            if co is None:
                continue
            wrong = [s for s, x, v in shards
                     if any(sum(co[i][c] * pow(x, i, P) for i in range(8)) % P != v[c] for c in range(20))]
            if len(wrong) <= 2:
                break
        bad += wrong
        data = bytes(co[i][c] % 256 for i in range(8) for c in range(20))
        ln = data[1]
        assert zlib.crc32(data[:2 + ln]) == int.from_bytes(data[2 + ln:6 + ln], 'big')
        frames[data[0]] = data[2:2 + ln]
    return b''.join(frames[i] for i in sorted(frames)).decode() + '|' + ','.join(sorted(bad))


def n18(e):
    c, f = e['card.json'], e['film.ppm']
    w, h = map(int, f.split(maxsplit=4)[1:3])
    img = np.frombuffer(f[-w * h * 3:], np.uint8).reshape(h, w, 3)
    lut = {v: x['nibble'] for x in c['calibration'] for v in x['samples']}
    for sign in (1, -1):
        rows = [np.roll(img[r, :, 0], sign * c['row_left_shifts'][r]) for r in range(h)]
        s = [lut.get(int(v), 0) for v in np.concatenate(rows)]
        d = bytes(s[i] * 16 + s[i + 1] for i in range(0, len(s) - 1, 2))[:c['size']]
        if hashlib.sha256(d).hexdigest() == c['archive_sha256']:
            return d[256:304].decode()


# ---------------------------------------------------------------- notebook chain
def decrypt(nb, n, previous_answer):
    page = nb['pages'][n - 1]
    body = base64.b64decode(page['body'])
    key = hashlib.sha256(previous_answer.encode() + bytes.fromhex(nb['salt'])).digest()
    stream, ctr = b'', 0
    while len(stream) < len(body):
        stream += hmac.new(key, struct.pack('>HI', n, ctr), hashlib.sha256).digest()
        ctr += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(body, stream)))
    return checked(plain, page['sha256']).decode()


def main(path):
    raw = open(path, 'rb').read()
    at = raw.index(b'qCFG')
    cfg = json.loads(raw[at + 8:at + 8 + struct.unpack('<I', raw[at + 4:at + 8])[0]])
    answer = token_from_audio(raw, cfg)
    print('token           =', answer)
    solvers = [n1, n2, n3, n4, n5, n6, n7, n8, n9, n10, n11, n12, n13, n14, n15, n16, n17, n18]
    for number, solver in enumerate(solvers, 1):
        note = json.loads(decrypt(cfg['notebook'], number, answer))
        evidence = {x['name']: x.get('json') if 'json' in x else base64.b64decode(x['base64'])
                    for x in note['evidence']}
        answer = solver(evidence)
        print(f'note {number:2d} solved  : {answer[:40]}{"..." if len(answer) > 40 else ""}', flush=True)
    print('FLAG:', decrypt(cfg['notebook'], 19, answer))


if __name__ == '__main__':
    main(sys.argv[1])
