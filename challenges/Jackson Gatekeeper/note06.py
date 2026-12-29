#!/usr/bin/env python3
"""Note 6: noisy degree-2 ANF recovery per output bit (random information sets)."""
import json, zlib, random
d = json.load(open('work/page06.txt'))
p = d['evidence'][0]['json']
mons = [0] + [1 << i for i in range(8)] + [(1 << i) | (1 << j) for i in range(8) for j in range(i+1, 8)]
def vec(x): return sum(1 << k for k, m in enumerate(mons) if x & m == m)
X = [vec(x) for x, _ in p['examples']]
random.seed(1)

def solve(rows, rhs):
    piv = {}
    for v, b in zip(rows, rhs):
        for c, (pv, pb) in piv.items():
            if v >> c & 1: v ^= pv; b ^= pb
        if not v:
            continue
        c = v.bit_length() - 1
        for k, (pv, pb) in piv.items():
            if pv >> c & 1: piv[k] = (pv ^ v, pb ^ b)
        piv[c] = (v, b)
    if len(piv) < len(mons):
        return None
    return sum(b << c for c, (_, b) in piv.items())

perm = [0] * 256
for bit in range(8):
    y = [o >> bit & 1 for _, o in p['examples']]
    best = (0, None)
    for it in range(20000):
        idx = random.sample(range(len(X)), 45)
        sol = solve([X[i] for i in idx], [y[i] for i in idx])
        if sol is None: continue
        score = sum((bin(sol & X[i]).count('1') & 1) == y[i] for i in range(len(X)))
        if score > best[0]: best = (score, sol)
        if best[0] > 0.85 * len(X) and it > 300: break
    print('bit', bit, 'agree', best[0], '/', len(X))
    for x in range(256):
        perm[x] |= (bin(best[1] & vec(x)).count('1') & 1) << bit
assert len(set(perm)) == 256, len(set(perm))
inv = {v: i for i, v in enumerate(perm)}
msg = bytes(inv[c] for c in p['ciphertext'])
print(msg, zlib.crc32(msg), p['crc32'])
assert zlib.crc32(msg) == p['crc32']
ans = msg.decode() + '|' + bytes(perm).hex()
open('work/answer06.txt', 'w').write(ans)
