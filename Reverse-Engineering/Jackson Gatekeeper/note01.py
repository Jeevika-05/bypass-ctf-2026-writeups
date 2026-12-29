#!/usr/bin/env python3
"""Note 1: recover opcode semantics + export permutation, invert the program."""
import json, itertools
d = json.load(open('work/page01.txt'))
ev = {e['name']: e['json'] for e in d['evidence']}
cal, prog = ev['calibration.json'], ev['program.json']
OPS = ['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']

def ex(op, r, a, b, inv=False):
    if op == 'XOR': r[a] ^= b
    elif op == 'ADD': r[a] = (r[a] + (-b if inv else b)) & 255
    elif op == 'ROL':
        n = b % 8
        if inv: n = (8 - n) % 8
        r[a] = ((r[a] << n) | (r[a] >> (8 - n))) & 255
    elif op == 'SWAP': r[a], r[b] = r[b], r[a]
    elif op == 'MIX': r[a] = (r[a] + (-r[b] if inv else r[b])) & 255
    elif op == 'MUL':
        m = b | 1
        if inv: m = pow(m, -1, 256)
        r[a] = (r[a] * m) & 255
    elif op == 'XORMIX': r[a] ^= r[b]

codes = sorted({i[0] for t in cal['compound_traces'] for i in t['instructions']} | {i[0] for i in prog['instructions']})
assert len(codes) == 7
solutions = []
for names in itertools.permutations(OPS):
    m = dict(zip(codes, names))
    cand = [set(range(20)) for _ in range(20)]
    try:
        for t in cal['compound_traces']:
            r = list(bytes.fromhex(t['before']))
            for o, a, b in t['instructions']:
                if m[o] in ('SWAP','MIX','XORMIX') and (a >= 20 or b >= 20 or a == b):
                    raise ValueError
                ex(m[o], r, a, b)
            out = bytes.fromhex(t['exported_after'])
            for slot in range(20):
                cand[slot] &= {j for j in range(20) if r[j] == out[slot]}
                if not cand[slot]:
                    raise ValueError
    except (ValueError, IndexError):
        continue
    assert all(len(c) == 1 for c in cand), cand
    perm = [c.pop() for c in cand]
    assert sorted(perm) == list(range(20))
    solutions.append((m, perm))
print('solutions:', len(solutions))
m, perm = solutions[0]
term = bytes.fromhex(prog['exported_terminal'])
r = [0] * 20
for slot, j in enumerate(perm):
    r[j] = term[slot]
for o, a, b in reversed(prog['instructions']):
    ex(m[o], r, a, b, inv=True)
ans = '|'.join([bytes(r).hex(), ','.join(map(str, perm)), ','.join(f'{o}:{m[o]}' for o in codes)])
print(ans)
open('work/answer01.txt', 'w').write(ans)
