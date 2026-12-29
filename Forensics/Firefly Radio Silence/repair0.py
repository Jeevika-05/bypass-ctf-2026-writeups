import sys, struct, zlib, itertools
sys.path.insert(0, 'work'); import fec
P = {a: (nb, N, b) for a, nb, N, b in fec.packets()}
nb, N, b = P[505]
syms = fec.s[505 + 9:505 + 9 + 88]
V = lambda t: int(t, 2)
c4, cE, c5, c2 = V('1001100'), V('0010110'), V('0100101'), V('0101010')
e1, e2, e0 = c2, c4, c4 ^ c5; e3 = cE ^ c4 ^ c2
G = {n: ((e3 if n & 8 else 0) ^ (e2 if n & 4 else 0) ^ (e1 if n & 2 else 0) ^ (e0 if n & 1 else 0)) for n in range(16)}
inv = {}
def decode_syms(sy):
    bits = [(v >> (3 - j)) & 1 for v in sy for j in range(4)][:350]
    nibs = []
    for i in range(50):
        w = 0
        for r in range(7): w = (w << 1) | bits[r * 50 + i]
        nibs.append(min(G, key=lambda n: bin(G[n] ^ w).count('1')))
    return bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, 50, 2))
def ok(by):
    return by[:2] == b'NR' and by[8] <= 12 and len(by) >= 13 + by[8] and zlib.crc32(by[:9 + by[8]]) == struct.unpack('>I', by[9 + by[8]:13 + by[8]])[0]
base = [int(c, 16) for c in syms]
print(ok(decode_syms(base)), decode_syms(base).hex())
found = []
for i in range(88):
    for v in range(16):
        if v == base[i]: continue
        t = list(base); t[i] = v
        if ok(decode_syms(t)): found.append((i, v))
print('single', found)
if not found:
    for i, j in itertools.combinations(range(88), 2):
        for v in range(16):
            if v == base[i]: continue
            for w in range(16):
                if w == base[j]: continue
                t = list(base); t[i] = v; t[j] = w
                if ok(decode_syms(t)): found.append((i, v, j, w))
    print('double', found)
for f in found[:3]:
    t = list(base)
    for k in range(0, len(f), 2): t[f[k]] = f[k + 1]
    print(decode_syms(t).hex())
