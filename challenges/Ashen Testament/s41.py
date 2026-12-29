"""Stage 41: Exponent Ledger (discrete logs) and Nonlinear Parity (quadratic ANF consensus)."""
import json, hashlib, itertools, random, zlib
o = json.load(open('work/s41/r1/observations.json')); p = o['p']
ex = [next(e for e in range(1, 65536, 2) if pow(b, e, p) == v) for b, v in o['calibration']]
a1 = ''.join(chr(pow(t, pow(ex[j % 8], -1, p-1), p)) for j, t in enumerate(o['target']))
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s41/r2/logic-samples.json')); S = q['examples']
mon = [0] + [1 << i for i in range(8)] + [1 << i | 1 << j for i, j in itertools.combinations(range(8), 2)]
vec = lambda x: sum(1 << k for k, m in enumerate(mon) if x & m == m)
V = [(vec(x), y) for x, y in S]; rng = random.Random(11)
def solve2(rows):
    piv = {}
    for v, r in rows:
        for b, (pv, pr) in piv.items():
            if v >> b & 1: v ^= pv; r ^= pr
        if not v:
            if r: return None
            continue
        b = v.bit_length() - 1
        for k, (pv, pr) in list(piv.items()):
            if pv >> b & 1: piv[k] = (pv ^ v, pr ^ r)
        piv[b] = (v, r)
    return sum(1 << b for b, (v, r) in piv.items() if r) if len(piv) == len(mon) else None
table = [0]*256
for j in range(8):
    best = (-1, 0)
    for it in range(3000):
        s = solve2([(v, y >> j & 1) for v, y in rng.sample(V, 45)])
        if s is None: continue
        sc = sum((bin(v & s).count('1') & 1) == (y >> j & 1) for v, y in V)
        if sc > best[0]: best = (sc, s)
        if sc >= 0.9*len(V): break
    print('bit', j, best[0], len(V))
    for x in range(256): table[x] |= (bin(vec(x) & best[1]).count('1') & 1) << j
assert len(set(table)) == 256
inv = {y: x for x, y in enumerate(table)}
c = q['ciphertext']; msg = bytes(inv[b] for b in (bytes.fromhex(c) if isinstance(c, str) else c))
print(msg, zlib.crc32(msg) == q['crc32'])
a2 = msg.decode() + '|' + bytes(table).hex()
open('work/s41/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
