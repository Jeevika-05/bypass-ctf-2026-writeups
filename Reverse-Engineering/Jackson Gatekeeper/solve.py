#!/usr/bin/env python3
"""Jackson Gatekeeper: recover the per-module opcode maps, run the VM, open the notebook.
usage: python3 solve.py Jackson_Gatekeeper.bin"""
import sys, json, struct, hashlib, itertools
from parse import load

M = 0xFFFF
OPS = ['PUSH','LOAD','SAVE','ADD','SUB','XOR','AND','OR','ROT','DUP','SWAP','DROP','MUL','NEG','SELECT','JNZ']

def step(op, arg, s, r, pc):
    s, r = list(s), list(r)
    npc = pc + 1
    if op == 'PUSH': s.append(arg)
    elif op == 'LOAD': s.append(r[arg % 8])
    elif op == 'SAVE': r[arg % 8] = s.pop()
    elif op in ('ADD','SUB','XOR','AND','OR','MUL'):
        b, a = s.pop(), s.pop()
        s.append({'ADD':a+b,'SUB':a-b,'XOR':a^b,'AND':a&b,'OR':a|b,'MUL':a*b}[op] & M)
    elif op == 'ROT':
        a, n = s.pop(), arg % 16
        s.append(((a << n) | (a >> (16 - n))) & M)
    elif op == 'DUP': s.append(s[-1])
    elif op == 'SWAP': s[-1], s[-2] = s[-2], s[-1]
    elif op == 'DROP': s.pop()
    elif op == 'NEG': s.append(-s.pop() & M)
    elif op == 'SELECT':
        c, b, a = s.pop(), s.pop(), s.pop()
        s.append(a if c else b)
    elif op == 'JNZ':
        if s.pop(): npc = arg
    return s, r, npc

def candidates(mod):
    cand = {}
    for c in mod['calibration']:
        code, arg = c['word']
        ok = set()
        for op in OPS:
            try:
                if list(step(op, arg, *c['before'])) == c['after']:
                    ok.add(op)
            except IndexError:
                pass
        cand[code] = cand.get(code, set(OPS)) & ok
    return cand

def assignments(cand):
    """all one-to-one opcode->operation maps consistent with the calibration"""
    codes = sorted(cand, key=lambda c: len(cand[c]))
    def rec(i, used, cur):
        if i == len(codes):
            yield dict(cur); return
        for op in sorted(cand[codes[i]] - used):
            cur[codes[i]] = op
            yield from rec(i + 1, used | {op}, cur)
            del cur[codes[i]]
    yield from rec(0, set(), {})

def run(opmap, code, prog, limit=1_000_000):
    words = [struct.unpack_from('<BH', code, prog['offset'] + 3*i) for i in range(prog['words'])]
    s, r, pc = prog['initial_stack'], prog['initial_registers'], 0
    for _ in range(limit):
        if pc >= len(words):
            return [list(s), list(r), pc]
        op, arg = words[pc]
        s, r, pc = step(opmap[op], arg, s, r, pc)
    raise RuntimeError('step limit')

def main(path):
    _, m, code = load(path)
    maps = []
    for mod in m['modules']:
        cand = candidates(mod)
        found = list(assignments(cand))
        print('module', mod['module'], 'maps:', len(found),
              'ambiguous:', {k: sorted(v) for k, v in cand.items() if len(v) != 1})
        maps.append(found)
    triples = []
    for mod, found in zip(m['modules'], maps):
        opmap = found[0]
        unknown = {struct.unpack_from('<B', code, p['offset']+3*i)[0]
                   for p in mod['programs'] for i in range(p['words'])} - set(opmap)
        print('module', mod['module'], 'uncalibrated opcodes in programs:', unknown)
        for p in mod['programs']:
            triples.append(run(opmap, code, p))
    token = hashlib.sha256(json.dumps(triples, separators=(',', ':')).encode('ascii')).hexdigest()
    print('token', token)
    json.dump({'token': token, 'triples': triples}, open('work/token.json', 'w'))

if __name__ == '__main__':
    main(sys.argv[1])
