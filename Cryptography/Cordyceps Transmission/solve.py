#!/usr/bin/env python3
# Cordyceps Transmission solver: decode the 11 ECC records -> token -> decrypt archive.
# usage: python3 solve.py Cordyceps_Transmission.dat out.bin
import sys, json, struct, hashlib, hmac, zlib, random

def par(x): return bin(x).count('1') & 1
def clmul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a <<= 1; b >>= 1
    return r

def bits_to_bytes(bits):
    bits = list(bits)
    assert len(bits) % 8 == 0, len(bits)
    return bytes(int(''.join(map(str, bits[i:i+8])), 2) for i in range(0, len(bits), 8))

def nearest(words, mbits, enc, pad, maxerr):
    table = [(enc(m), m) for m in range(1 << mbits)]
    out = []
    for w in words:
        best = min(table, key=lambda t: bin(t[0] ^ w).count('1'))
        d = bin(best[0] ^ w).count('1')
        assert d <= maxerr, (w, d)
        out += [(best[1] >> (mbits - 1 - i)) & 1 for i in range(mbits)]
    if pad: out = out[:-pad]
    return bits_to_bytes(out)

def ext_hamming(r):
    def enc(m):
        d = [(m >> i) & 1 for i in range(4)]       # data bit 0 first -> pos 3,5,6,7
        p = [0] * 9
        p[3], p[5], p[6], p[7] = d
        p[1] = p[3] ^ p[5] ^ p[7]
        p[2] = p[3] ^ p[6] ^ p[7]
        p[4] = p[5] ^ p[6] ^ p[7]
        p[8] = 0
        p[8] = sum(p[1:8]) & 1
        return sum(p[i] << (i - 1) for i in range(1, 9))
    return nearest(r['words'], r['message_bits'], enc, r['pad_bits'], r['max_errors'])

def cyc(r):
    g = r['generator']
    return nearest(r['words'], r['message_bits'], lambda m: clmul(m, g), r['pad_bits'], r['max_errors'])

def rm(r):
    def enc(m):
        c = 0
        for x in range(32):
            b = par((m & 31) & x) ^ ((m >> 5) & 1)
            c |= b << x
        return c
    return nearest(r['words'], r['message_bits'], enc, r['pad_bits'], r['max_errors'])

def unstructured(r):
    B = r['basis']
    def enc(m):
        c = 0
        for i, b in enumerate(B):
            if (m >> i) & 1: c ^= b
        return c
    return nearest(r['words'], r['message_bits'], enc, r['pad_bits'], r['max_errors'])

def conv(r):
    bits = r['bits']; n = len(bits) // 2
    def step(s, v):
        z = ((s << 1) | v) & 7
        return (par(z & 7), par(z & 5)), z & 3
    INF = 10**9
    # suffix cost: best[t][s] = min cost from step t in state s to the end (tail forces inputs 0 for last 2 steps)
    best = [[INF] * 4 for _ in range(n + 1)]
    best[n][0] = 0
    for t in range(n - 1, -1, -1):
        for s in range(4):
            for v in ((0, 1) if t < n - 2 else (0,)):
                o, ns = step(s, v)
                c = (o[0] != bits[2*t]) + (o[1] != bits[2*t+1]) + best[t+1][ns]
                best[t][s] = min(best[t][s], c)
    s = 0; res = []
    for t in range(n):
        for v in ((0, 1) if t < n - 2 else (0,)):
            o, ns = step(s, v)
            c = (o[0] != bits[2*t]) + (o[1] != bits[2*t+1]) + best[t+1][ns]
            if c == best[t][s]:
                res.append(v); s = ns; break
    print('  conv: total dist', best[0][0], 'inputs', len(res))
    return bits_to_bytes(res[:-2])

def solve_mod(A, b, p):
    n = len(A); M = [A[i][:] + [b[i]] for i in range(n)]
    for c in range(n):
        piv = next((r for r in range(c, n) if M[r][c] % p), None)
        if piv is None: return None
        M[c], M[piv] = M[piv], M[c]
        inv = pow(M[c][c], -1, p)
        M[c] = [x * inv % p for x in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]; M[r] = [(x - f * y) % p for x, y in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]

def primefield(r):
    p = 257; rows = r['rows']; rnd = random.Random(1)
    bestc, bestp = 0, None
    for _ in range(200000):
        sub = rnd.sample(rows, 14)
        co = solve_mod([[pow(x, k, p) for k in range(14)] for x, _ in sub], [y for _, y in sub], p)
        if co is None: continue
        cnt = sum(sum(c * pow(x, k, p) for k, c in enumerate(co)) % p == y for x, y in rows)
        if cnt > bestc: bestc, bestp = cnt, co
        if cnt >= len(rows) - 5: break
    print('  primefield: agree', bestc, 'of', len(rows))
    assert bestc >= len(rows) - 5 and all(0 <= c < 256 for c in bestp)
    return bytes(bestp)

def quaternary(r):
    digs = []
    for w in r['words']:
        cnt = [w.count(d) for d in range(4)]; digs.append(max(range(4), key=lambda d: cnt[d]))
        assert max(cnt) >= 5
    return bytes(digs[i] << 6 | digs[i+1] << 4 | digs[i+2] << 2 | digs[i+3] for i in range(0, len(digs), 4))

def tiles(r):
    out = b''
    for t in r['tiles']:
        t = [row[:] for row in t]
        bad_r = [i for i in range(5) if sum(t[i]) & 1]
        bad_c = [j for j in range(5) if sum(t[i][j] for i in range(5)) & 1]
        if bad_r and bad_c:
            assert len(bad_r) == 1 and len(bad_c) == 1
            t[bad_r[0]][bad_c[0]] ^= 1
        else:
            assert len(bad_r) + len(bad_c) <= 1   # error sits in a parity bit only
        v = 0
        for i in range(4):
            for j in range(4): v = v << 1 | t[i][j]
        out += struct.pack('>H', v)
    return out

def prefix(r):
    L = r['lengths']
    syms = sorted(range(16), key=lambda s: (L[s], s))
    codes = {}; code = 0; prev = L[syms[0]]
    for i, s in enumerate(syms):
        if i == 0: code = 0
        else: code = (code + 1) << (L[s] - prev)
        prev = L[s]; codes[format(code, '0%db' % L[s])] = s
    bits = r['bits']; cur = ''; nibs = []
    for ch in bits:
        cur += ch
        if cur in codes: nibs.append(codes[cur]); cur = ''
    print('  prefix: nibbles', len(nibs), 'leftover bits', repr(cur))
    if len(nibs) % 2: nibs = nibs[:-1]
    return bytes(nibs[i] << 4 | nibs[i+1] for i in range(0, len(nibs), 2))

def punct(r):
    out = b''
    for row in r['rows']:
        sols = [b for b in range(256) if all(par(b & row['masks'][i]) == v for i, v in row['present'])]
        assert len(sols) == 1, sols
        out += bytes(sols)
    return out

SOLVERS = {
    'Extended Hamming': ext_hamming, 'Binary BCH-like cyclic': cyc, 'Binary Golay': cyc,
    'Reed Muller first order': rm, 'Unstructured binary linear code': unstructured,
    'Convolutional transmission': conv, 'Prime-field evaluation code': primefield,
    'Quaternary majority': quaternary, 'Product parity tiles': tiles,
    'Canonical prefix stream': prefix, 'Punctured parity projection': punct,
}

def main(inp, outp):
    d = open(inp, 'rb').read()
    assert d[:4] == b'SPC9'
    n = struct.unpack('<I', d[4:8])[0]
    hdr = json.loads(d[8:8+n]); ct = d[8+n:]
    token = b''
    for r in hdr['records']:
        b = SOLVERS[r['mode']](r)
        print(r['mode'], len(b), b.hex()); token += b
    tok = token.hex().encode(); print('token', tok.decode())
    a = hdr['archive']; key = hashlib.sha256(tok).digest(); nonce = bytes.fromhex(a['nonce'])
    ks = b''; c = 0
    while len(ks) < len(ct):
        ks += hmac.new(key, nonce + struct.pack('>I', c), hashlib.sha256).digest(); c += 1
    pt = bytes(x ^ y for x, y in zip(ct, ks))
    data = zlib.decompress(pt)
    print('inflated', len(data), 'expected', a['bytes'], 'sha ok', hashlib.sha256(data).hexdigest() == a['sha256'])
    open(outp, 'wb').write(data)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
