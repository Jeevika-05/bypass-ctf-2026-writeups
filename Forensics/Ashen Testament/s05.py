"""Stage 5: Reversible Loom (exhaust rule x rotation) and Adjacent Powers."""
import json, hashlib
L = json.load(open('work/s05/r1/loom.json')); W = L['width']; M = (1 << W) - 1
def rol(x, r): r %= W; return ((x << r) | (x >> (W - r))) & M
def F(x, rule):
    l, rt = rol(x, 1), rol(x, -1); out = 0
    for i in range(8):
        if rule >> i & 1:
            out |= (l if i & 4 else l ^ M) & (x if i & 2 else x ^ M) & (rt if i & 1 else rt ^ M)
    return out
hits = []
for rule in range(256):
    states = []
    for c in L['calibration']:
        a, b = c['initial']
        for _ in range(c['steps']): a, b = b, a ^ F(b, rule)
        states.append((a, b, c['exported']))
    for r in range(W):
        for sign in (1, -1):
            if all([rol(a, sign*r), rol(b, sign*r)] == e for a, b, e in states):
                hits.append((rule, r, sign))
print('hits', hits)
rule, r, sign = hits[0]
a, b = (rol(x, -sign*r) for x in L['exported_terminal'])
for _ in range(L['main_steps']): a, b = b ^ F(a, rule), a
# rotation = integer rotate-left applied on export
rot = r if sign == 1 else (W - r) % W
a1 = f'{rule},{rot},{a},{b}'
print(a1, 'sign', sign)
o = json.load(open('work/s05/r2/observations.json'))
p = {m: n for _, m, n in o['probes']}
inv = {v: k for k, v in p.items()}
a2 = ','.join(str(inv[t]) for t in o['target'])
print(a2, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s05/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
