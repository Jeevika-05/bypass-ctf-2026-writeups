#!/usr/bin/env python3
"""Shared byte-register VM used by several notes."""
import itertools
OPS = ['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
REGREG = ('SWAP','MIX','XORMIX')

def ex(op, r, a, b, inv=False):
    if op == 'XOR': r[a] ^= b
    elif op == 'ADD': r[a] = (r[a] + (-b if inv else b)) & 255
    elif op == 'ROL':
        n = (-b if inv else b) % 8
        r[a] = ((r[a] << n) | (r[a] >> (8 - n))) & 255
    elif op == 'SWAP': r[a], r[b] = r[b], r[a]
    elif op == 'MIX': r[a] = (r[a] + (-r[b] if inv else r[b])) & 255
    elif op == 'MUL': r[a] = (r[a] * (pow(b | 1, -1, 256) if inv else b | 1)) & 255
    elif op == 'XORMIX': r[a] ^= r[b]

def recover(traces, size):
    """traces: (before bytes, [(op,a,b)], exported bytes) -> list of (opmap, perm)"""
    codes = sorted({i[0] for _, ins, _ in traces for i in ins})
    assert len(codes) == 7, codes
    sols = []
    for names in itertools.permutations(OPS):
        m = dict(zip(codes, names))
        cand = [set(range(size)) for _ in range(size)]
        ok = True
        for before, ins, out in traces:
            r = list(before)
            for o, a, b in ins:
                if a >= size or (m[o] in REGREG and (b >= size or a == b)):
                    ok = False
                    break
                ex(m[o], r, a, b)
            if ok:
                for slot in range(size):
                    cand[slot] &= {j for j in range(size) if r[j] == out[slot]}
                    if not cand[slot]:
                        ok = False
                        break
            if not ok:
                break
        if ok:
            assert all(len(c) == 1 for c in cand), cand
            sols.append((m, [min(c) for c in cand]))
    return sols

def reverse(m, perm, program, terminal):
    r = [0] * len(perm)
    for slot, j in enumerate(perm):
        r[j] = terminal[slot]
    for o, a, b in reversed(program):
        ex(m[o], r, a, b, inv=True)
    return bytes(r)
