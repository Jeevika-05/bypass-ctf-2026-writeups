#!/usr/bin/env python3
"""The Last Witness: rebuild BBSRAM from the replay captures and recover the records.
Run from the challenge folder after unzipping The_Last_Witness.zip into work/x."""
import hashlib, itertools, os, struct
from captures import decode

HERE = os.path.dirname(os.path.abspath(__file__))
X = os.path.join(HERE, 'work', 'x') + os.sep

# ---- 1. unscramble the ROM (A0-A11 and D0-D7 from descramble.py; A12=13, A13=10, A14=14)
APERM = [3, 8, 0, 1, 4, 11, 6, 2, 5, 9, 12, 7, 13, 10, 14]
DPERM = [4, 2, 7, 0, 6, 1, 5, 3]
rom = open(X + 'reader.bin', 'rb').read()
dmap = bytes(sum(((v >> DPERM[i]) & 1) << i for i in range(8)) for v in range(256))
fw = bytes(dmap[rom[sum(((a >> i) & 1) << APERM[i] for i in range(15))]] for a in range(32768))
le = lambda o: fw[o] | fw[o + 1] << 8

# ---- 2. GF(2) equations from every frame with a good CRC16
remap = {}                                   # physical address -> (share1, share2)
for i in range(6):
    a1, a2 = le(0x2200 + 4 * i), le(0x2202 + 4 * i)
    remap[a1] = remap[a2] = (a1, a2)
BANK = {0x73: (0x2000, 0x2240), 0xB6: (0x2090, 0x2246)}

def var(addr):                               # logical byte -> variable number
    return (remap[addr][0] if addr in remap else addr) - 0x3000

pivots = {}
def add(row, rhs):
    while row:
        p = row.bit_length() - 1
        if p not in pivots:
            pivots[p] = (row, rhs); return True
        row ^= pivots[p][0]; rhs ^= pivots[p][1]
    return rhs == 0

bitmap, nframes, bad_eq = None, 0, 0
later = {}
dups = {}                                    # queries answered twice with different data
for name, (trace, by, frames, *_) in decode().items():
    # matrix key = the bytes read back from the column expander (address 0x43)
    key = [trace[i + 3] for i, x in enumerate(trace) if x == 'S' and trace[i + 1] == 0x43]
    print(name, 'matrix key', bytes(key).hex(' '))
    count = {}
    for p, ok in frames:
        if ok: count.setdefault(p[:2], set()).add(p)
    for p, ok in frames:
        if not ok: continue
        if p[0] == 0x4A: bitmap = p[3:11]
        if p[0] not in BANK: continue
        base, badtab = BANK[p[0]]
        bad = {le(badtab + 2 * i) for i in range(3)}
        q = p[1]; nframes += 1
        eqs = []
        for out in range(8):
            masks = [0] * 8
            for term in range(3):
                m, a, i1, i2, off, rot = fw[base + out * 18 + term * 6:][:6]
                r5 = (q * m + a) & 0xFF
                r5 ^= key[i1]
                r5 = (r5 + ((key[i2] << 4 | key[i2] >> 4) & 0xFF)) & 0x7F
                addr = 0x3000 + (r5 * 8 & 0x700) + (((r5 * 8 & 0xFF) + off) & 0xFF)
                if addr in bad: continue
                r = (rot + q) & 7
                for b in range(8):
                    masks[b] ^= 1 << (var(addr) * 8 + (b - r) % 8)
            eqs += [(masks[b], (p[3 + out] >> b) & 1) for b in range(8)]
        if len(count[p[:2]]) > 1:
            later.setdefault((name, p[:2]), []).append(eqs)
        else:
            for row, rhs in eqs: bad_eq += not add(row, rhs)

def fits(eqs):
    global pivots
    saved = dict(pivots)
    ok = all([add(row, rhs) for row, rhs in eqs])
    pivots = saved
    return ok

for cands in later.values():
    good = [e for e in cands if fits(e)]
    if len(good) == 1:
        for row, rhs in good[0]: add(row, rhs)
        nframes += 1
print('frames used', nframes, 'rank', len(pivots), 'inconsistent equations', bad_eq)

# ---- 3. back-substitute (bits that no equation pins down stay unknown)
known = {}
for p in sorted(pivots):
    row, rhs = pivots[p]
    rest = row ^ (1 << p); val = rhs; good = True
    while rest:
        k = rest.bit_length() - 1; rest ^= 1 << k
        if k not in known: good = False; break
        val ^= known[k]
    if good: known[p] = val

# pivots that depend on free variables: fully reduce once more
for p in sorted(pivots):
    row, rhs = pivots[p]
    for k in [k for k in pivots if k < p and row >> k & 1]:
        row ^= pivots[k][0]; rhs ^= pivots[k][1]
    pivots[p] = (row, rhs)
    if row == 1 << p: known[p] = rhs

def logical(addr):
    v = var(addr) * 8
    if any(v + b not in known for b in range(8)): return None
    return sum(known[v + b] << b for b in range(8))

# ---- 4. parse the 64 record slots
ORDER = fw[0x16A0:0x16B0]
SBOX = fw[0x1700:0x1800]
INV = bytes(SBOX.index(i) for i in range(256))

def crc8(data):
    c = 0xA5
    for b in data:
        c ^= b
        for _ in range(8): c = ((c << 1) ^ (7 if c & 0x80 else 0)) & 0xFF
    return c

recs = {}
for slot in range(64):
    committed = bitmap[slot // 8] >> (7 - slot % 8) & 1
    r = [logical(0x3000 + slot * 16 + ORDER[i]) for i in range(1, 16)]
    miss = [i for i, v in enumerate(r) if v is None]
    if not committed: print('slot', slot, 'not committed'); continue
    if miss: print('slot', slot, 'unknown bytes', miss); continue
    serial = r[0] | r[1] << 8
    if (serial * 0x1D + 0x13) & 0x3F == slot: recs[serial] = r

# ---- 5. undo S-box + delta coding, keep complete groups of the newest generation
def deltas(r):
    s0, s1 = r[0], r[1]
    out = []
    for ch in range(4):
        o0, o1 = r[3 + 2 * ch], r[4 + 2 * ch]
        r4 = ch * 0x11
        dl = (INV[o0] - r4 - s0) & 0xFF
        carry = (((dl + s0) & 0xFF) + r4) >> 8
        dh = ((INV[o1] - r4 - carry) & 0xFF) ^ o0 ^ s1
        out.append(dl | dh << 8)
    return out

# ---- 4b. slots with share-split bytes: logical = X[a1] ^ rl(X[a2]); X[a2] is never
# readable on its own.  The second bitmap-style frame (sub_0C00, type D2) folds the 12
# raw bytes into six check bytes; together with the record CRC-8 that fixes them.
checks = next(p[3:9] for _, (_, _, frames, *_) in decode().items() for p, ok in frames if ok and p[0] == 0xD2)
pairs = [(le(0x2200 + 4 * i), le(0x2202 + 4 * i)) for i in range(6)]
rl = lambda v: ((v << 1) | (v >> 7)) & 0xFF
words = []
for a1, a2 in pairs:
    v = logical(a1)
    words.append([(v ^ rl(x)) | x << 8 for x in range(256)])

def fold(wa, wb, wc, wd):                    # two check bytes of sub_0C00
    s1 = wa + wb; lo, hi, c = s1 & 0xFF, s1 >> 8 & 0xFF, s1 >> 16
    s2 = wc + wd + c; l2, h2, c2 = s2 & 0xFF, s2 >> 8 & 0xFF, s2 >> 16
    return rl(hi) ^ lo, ((l2 ^ h2) & 0x0F) + (((c << 4) + (c2 << 5)) & 0xFF)

cands = []                                   # per slot: (x, y) that satisfy the CRC
for k in (0, 2, 4):
    slot = (pairs[k][0] - 0x3000) // 16
    base = [logical(0x3000 + slot * 16 + o) for o in range(16)]
    found = []
    for x in range(256):
        for y in range(256):
            mem = list(base)
            mem[pairs[k][1] & 15] = x; mem[pairs[k + 1][1] & 15] = y
            # the capture side stored the plain share pair: first cell is X = V ^ rl(share)
            mem[pairs[k][0] & 15] = base[pairs[k][0] & 15] ^ rl(x)
            mem[pairs[k + 1][0] & 15] = base[pairs[k + 1][0] & 15] ^ rl(y)
            r = [mem[ORDER[i]] for i in range(1, 16)]
            serial = r[0] | r[1] << 8
            if (serial * 0x1D + 0x13) & 0x3F != slot: continue
            prev = [0] * 4
            for t in range(serial & ~7, serial + 1):
                rr = r if t == serial else recs.get(t)
                prev = [(p + d) & 0xFFFF for p, d in zip(prev, deltas(rr))]
            raw = r[:3] + list(struct.pack('<4H', *prev)) + [r[11], r[12], r[14]]
            if crc8(raw) == r[13]: found.append((x, y, r, serial))
    print('slot', slot, 'CRC candidates', len(found))
    cands.append(found)

sols = []
for a in cands[0]:
    w0, w1 = words[0][a[0]], words[1][a[1]]
    for b in cands[1]:
        w2, w3 = words[2][b[0]], words[3][b[1]]
        if fold(w0, w3, w1, w2) != (checks[0], checks[1]): continue
        for c in cands[2]:
            w4, w5 = words[4][c[0]], words[5][c[1]]
            if fold(w2, w5, w3, w4) == (checks[2], checks[3]) and fold(w4, w1, w5, w0) == (checks[4], checks[5]):
                sols.append((a, b, c))
print('share solutions', len(sols))
assert len(sols) == 1
for x, y, r, serial in sols[0]:
    recs[serial] = r
    print('repaired serial', serial)

gens = sorted({r[14] for r in recs.values()})
# 8-bit generation counter: newest = the one with no successor (modulo 256)
gen = [g for g in gens if (g + 1) & 0xFF not in gens]
assert len(gen) == 1, gens
gen = gen[0]
print('generations', gens, 'latest', gen)

def sample_group(start, want):
    prev = [0] * 4; rows = []
    for s in range(start, start + 8):
        r = recs.get(s)
        if r is None or r[14] != want: return None, 'sample %d missing' % s
        prev = [(a + d) & 0xFFFF for a, d in zip(prev, deltas(r))]
        raw = [r[0], r[1], r[2]] + list(struct.pack('<4H', *prev)) + [r[11], r[12], r[14]]
        if crc8(raw) != r[13]: return None, 'sample %d CRC bad' % s
        rows.append([s] + prev + [r[11] | r[12] << 8])
    return rows, 'complete'

groups = []
for start in sorted({s & ~7 for s, r in recs.items() if r[14] == gen}):
    rows, why = sample_group(start, gen)
    print('group starting', start, why)
    if rows: groups.append(rows)
# serials wrap at 65536: order groups by age relative to the newest serial
serials = sorted(s for s, r in recs.items() if r[14] == gen)
oldest = max(serials, key=lambda s: (s - max((t for t in serials if t < s), default=serials[-1] - 65536)))
groups.sort(key=lambda g: (g[0][0] - oldest + 8) & 0xFFFF)
stream = b''
for g in groups:
    for row in g:
        print('  ', row)
        stream += struct.pack('<6H', *row)
print(len(stream), 'bytes')
print('FLAG: BYPASS_CTF{%s}' % hashlib.sha256(stream).hexdigest())
