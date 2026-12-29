#!/usr/bin/env python3
"""Note 20: recover slot order/masks and opcode meanings, reverse the 16-register program."""
import json, hashlib, itertools, collections
d = json.load(open('work/page20.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
asm = o['assembly']
fits = []
for order in itertools.permutations(range(4)):      # order[slot] = logical field stored there
    masks, score = [], 0
    for slot, f in enumerate(order):
        m, n = collections.Counter(l[f] ^ p[slot] for l, p in asm).most_common(1)[0]
        masks.append(m); score += n
    fits.append((score, order, masks))
fits.sort(reverse=True)
_, order, masks = fits[0]
print('packing', fits[:2])
def unpack(p):
    f = [0] * 4
    for slot, x in enumerate(order): f[x] = p[slot] ^ masks[slot]
    return f
OPS = ['XOR', 'ADDSUB', 'ROL', 'SWAP']
def ex(op, r, a, b, c, inv=False):
    if op == 'XOR': r[a] ^= r[b] ^ r[c]
    elif op == 'ADDSUB': r[a] = (r[a] + (-1 if inv else 1) * (r[b] - r[c])) & 255
    elif op == 'ROL':
        n = r[b] & 7
        if inv: n = (8 - n) % 8
        r[a] = ((r[a] << n) | (r[a] >> (8 - n))) & 255
    elif op == 'SWAP': r[a], r[b] = r[b], r[a]
traces = [(x, [unpack(i) for i in ins], y) for x, ins, y in o['traces']]
prog = [unpack(i) for i in o['program']]
codes = sorted({i[0] for i in prog} | {i[0] for _, ins, _ in traces for i in ins})
assert len(codes) == 4, codes
sols = []
for names in itertools.permutations(OPS):
    m = dict(zip(codes, names))
    good = True
    for before, ins, after in traces:
        r = before[:]
        for c_, a, b, c in ins:
            ex(m[c_], r, a, b, c)
        if r != after:
            good = False; break
    if good: sols.append(m)
print('solutions', sols)
r = o['terminal'][:]
for c_, a, b, c in reversed(prog):
    ex(sols[0][c_], r, a, b, c, inv=True)
ans = bytes(r).hex()
assert hashlib.sha256(ans.encode()).hexdigest() == o['answer_sha256']
print(ans)
open('work/answer20.txt', 'w').write(ans)
