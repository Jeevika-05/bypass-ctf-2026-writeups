#!/usr/bin/env python3
"""Clockwork Requiem: recover the VM from TRCE, invert PROG from TERM.
usage: python solve.py [Clockwork_Requiem.cvm]"""
import sys, struct, json, collections, zlib

d = open(sys.argv[1] if len(sys.argv) > 1 else 'Clockwork_Requiem.cvm', 'rb').read()
C, o = {}, 4
while o + 8 <= len(d):
    t, n = d[o:o+4].decode(), struct.unpack('>I', d[o+4:o+8])[0]
    C[t] = d[o+8:o+8+n]
    o += 8 + n

# physical instruction -> (operation, a, b); operation order fitted on the traces
NAMES = ['SWAP', 'ROL', 'ADD', 'MIX', 'XORMIX', 'MUL', 'XOR']
def dec(p):
    return NAMES[p[1] ^ 0x9e], p[0] ^ 0x75, p[2] ^ 3

def rol(x, r):
    r &= 7
    return ((x << r) | (x >> (8 - r))) & 255

def step(s, op, a, b):
    if op == 'XOR': s[a] ^= b
    elif op == 'ADD': s[a] = (s[a] + b) & 255
    elif op == 'ROL': s[a] = rol(s[a], b)
    elif op == 'SWAP': s[a], s[b] = s[b], s[a]
    elif op == 'MIX': s[a] = (s[a] + s[b]) & 255
    elif op == 'MUL': s[a] = (s[a] * (2*b + 1)) & 255
    elif op == 'XORMIX': s[a] ^= s[b]

def unstep(s, op, a, b):
    if op == 'XOR': s[a] ^= b
    elif op == 'ADD': s[a] = (s[a] - b) & 255
    elif op == 'ROL': s[a] = rol(s[a], -b)
    elif op == 'SWAP': s[a], s[b] = s[b], s[a]
    elif op == 'MIX':
        assert a != b, 'MIX a,a is not invertible'
        s[a] = (s[a] - s[b]) & 255
    elif op == 'MUL': s[a] = (s[a] * pow(2*b + 1, -1, 256)) & 255
    elif op == 'XORMIX':
        assert a != b, 'XORMIX a,a is not invertible'
        s[a] ^= s[b]

def traces(T):
    o = 0
    while o < len(T):
        n = T[o]; o += 1
        before = T[o:o+80]; o += 80
        ins = [dec(T[o+3*i:o+3*i+3]) for i in range(n)]; o += 3*n
        yield before, ins, T[o:o+80]
        o += 80

def run(s, prog):
    s = list(s)
    for i in prog:
        step(s, *i)
    return s

# export[i] = state[perm[i]] ^ key[i]  (fitted, then checked on every trace)
ex = list(traces(C['TRCE']))
final = [(run(b, ins), a) for b, ins, a in ex]
perm = []
for i in range(80):
    (key, hits), j = max(((collections.Counter(a[i] ^ s[j] for s, a in final).most_common(1)[0], j)
                          for j in range(80)), key=lambda x: x[0][1])
    assert hits == len(final), 'export model does not fit cell %d' % i
    perm.append((j, key))
print('[+] model matches all %d traces' % len(ex))

state = [0]*80
for i, (j, key) in enumerate(perm):
    state[j] = C['TERM'][i] ^ key
P = C['PROG']
for k in range(len(P) - 3, -1, -3):
    unstep(state, *dec(P[k:k+3]))
frame = bytes(state)
print('[+] initial frame:', frame)
assert frame[:2] == b'CV'
n = frame[2]
data, crc = frame[3:3+n], frame[3+n:7+n]
assert zlib.crc32(data) == struct.unpack('>I', crc)[0], 'CRC mismatch'
print('[+] dispatch (CRC ok):', data)
open('dispatch.bin', 'wb').write(data)
open('arcv.bin', 'wb').write(C['ARCV'])
