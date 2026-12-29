import sys, struct, zlib
import fec

P = fec.packets()
V = lambda t: int(t, 2)
c4, cE, c5, c2 = V('1001100'), V('0010110'), V('0100101'), V('0101010')
e1, e2, e0 = c2, c4, c4 ^ c5
e3 = cE ^ c4 ^ c2
G = {}
for n in range(16):
    w = 0
    for bit, e in ((3, e3), (2, e2), (1, e1), (0, e0)):
        if (n >> bit) & 1:
            w ^= e
    G[n] = w
wts = sorted({bin(a ^ b).count('1') for a in G.values() for b in G.values() if a != b})
print('min dist', wts[0], 'distinct', len(set(G.values())))


def dec(w):
    best = min(G, key=lambda n: bin(G[n] ^ w).count('1'))
    return best, bin(G[best] ^ w).count('1')


pkts = []
for a, nb, N, b in P:
    nibs = []
    errs = 0
    for i in range(N):
        w = 0
        for r in range(7):
            w = (w << 1) | b[r * N + i]
        n, d = dec(w)
        nibs.append(n)
        errs += d
    by = bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, N, 2))
    print(a, nb, 'corrected bits', errs, by.hex())
    pkts.append(by)
import pickle
pickle.dump(pkts, open('pkts.pkl', 'wb'))

# ---- reassemble
good = {}
scrc = None
for by in pkts:
    if by[:2] != b'NR':
        continue
    idx, total, scrc_, ln = by[2], by[3], struct.unpack('>I', by[4:8])[0], by[8]
    data = by[9:9 + ln]
    crc = struct.unpack('>I', by[9 + ln:13 + ln])[0] if len(by) >= 13 + ln else None
    ok = crc is not None and zlib.crc32(by[:9 + ln]) == crc
    ok2 = crc is not None and zlib.crc32(data) == crc
    print('idx', idx, 'total', total, 'len', ln, 'crc ok(hdr+data)', ok, 'crc ok(data)', ok2)
    if ok or ok2:
        good.setdefault(idx, data)
        scrc = scrc_
print(sorted(good))
stream = b''.join(good[i] for i in sorted(good))
print(len(stream), stream.hex())
print('stream crc ok', zlib.crc32(stream) == scrc, hex(scrc) if scrc else None)
txt = zlib.decompress(stream)
print(txt)
open('dispatch.txt', 'wb').write(txt)
