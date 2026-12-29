"""Stage 10: Packed Oracle (unpack VM, invert program) and Field of Mirrors (error-correcting interpolation)."""
import json, itertools, collections, sys
sys.path.append('.')
from gf import *
d = 'work/s10/r1/'
fx = json.load(open(d + 'assembler-fixtures.json'))['fixtures']
fields, masks = [], []
for pos in range(3):
    best = max((collections.Counter(bytes.fromhex(f['packed'])[pos] ^ f['logical'][k] for f in fx).most_common(1)[0][::-1] + (k,)) for k in range(3))
    fields.append(best[2]); masks.append(best[1])
def unpack(b):
    out = []
    for i in range(0, len(b), 3):
        t = [0]*3
        for pos in range(3): t[fields[pos]] = b[i+pos] ^ masks[pos]
        out.append(t)
    return out
ops = sorted({i[0] for t in json.load(open(d + 'compound-traces.json'))['traces'] for i in unpack(bytes.fromhex(t['packed_stream']))})
print('fields', fields, 'masks', masks, 'opcodes', ops)
tr = json.load(open(d + 'compound-traces.json'))['traces']
NAMES = ['XOR', 'ADD', 'ROL', 'SWAP', 'MIX', 'MUL', 'XORMIX']
def step(r, op, a, b, inv=False):
    a %= 16
    if op == 'XOR': r[a] ^= b
    elif op == 'ADD': r[a] = (r[a] + (-b if inv else b)) & 255
    elif op == 'ROL':
        k = (-b if inv else b) % 8; r[a] = ((r[a] << k) | (r[a] >> (8 - k))) & 255
    elif op == 'SWAP': r[a], r[b % 16] = r[b % 16], r[a]
    elif op == 'MIX':
        assert not (inv and a == b % 16); r[a] = (r[a] + (-r[b % 16] if inv else r[b % 16])) & 255
    elif op == 'MUL': r[a] = r[a] * (pow(b | 1, -1, 256) if inv else (b | 1)) & 255
    elif op == 'XORMIX': r[a] ^= r[b % 16]
sols = []
for perm in itertools.permutations(NAMES, len(ops)):
    m = dict(zip(ops, perm)); poss = [set(range(16)) for _ in range(16)]
    for t in tr:
        r = list(bytes.fromhex(t['before']))
        for o, a, b in unpack(bytes.fromhex(t['packed_stream'])): step(r, m[o], a, b)
        ex = bytes.fromhex(t['exported_after'])
        if sorted(r) != sorted(ex): break
        for i in range(16): poss[i] &= {k for k in range(16) if r[k] == ex[i]}
        if not all(poss): break
    else:
        sols.append((m, poss))
print('mappings', len(sols), [sorted(x) for x in sols[0][1]])
m, poss = sols[0]; order = [min(x) for x in poss]; assert sorted(order) == list(range(16))
ex = bytes.fromhex(json.load(open(d + 'terminal.json'))['exported'])
r = [0]*16
for i, k in enumerate(order): r[k] = ex[i]
for o, a, b in reversed(unpack(open(d + 'program.bin', 'rb').read())): step(r, m[o], a, b, True)
j = lambda v: ','.join(map(str, v))
a1 = f"{bytes(r).hex()}|{j(fields)}|{j(masks)}|{j(order)}|{','.join(f'{k}:{m[k]}' for k in ops)}"
print(a1)

d = 'work/s10/r2/'
B = json.load(open(d + 'bench.json')); M = json.load(open(d + 'mirrors.json'))
primes = [n for n in range(B['prime_interval'][0], B['prime_interval'][1] + 1) if all(n % q for q in range(2, 260))]
p = max(primes, key=lambda n: sum((a*b + c) % n == res for a, b, c, res in B['register_tests']))
good = sum((a*b + c) % p == res for a, b, c, res in B['register_tests'])
tc = B['tag_calibration']
for (x1, t1), (x2, t2) in itertools.combinations(tc, 2):
    if (x1 - x2) % p == 0: continue
    g = (t1 - t2) * pow(x1 - x2, -1, p) % p; off = (t1 - g*x1) % p
    if g and sum((g*x + off) % p == t for x, t in tc) >= len(tc) - B['tag_faults']: break
print('p', p, good, len(B['register_tests']), 'gain', g, 'bias', off)
rows = [((row['tag'] - off) * pow(g, -1, p) % p, row['pair']) for row in M['rows']]
deg, E = M['degree'], M['corrupted_pairs']
S = welch([(x, (u + v) % p) for x, (u, v) in rows], deg, E, p)
Pr = welch([(x, u*v % p) for x, (u, v) in rows], 2*deg, E, p)
D = [0]*(2*deg+1)
for i in range(deg+1):
    for k in range(deg+1): D[i+k] += S[i]*S[k]
R = sqrt_poly([(a - 4*b) % p for a, b in zip(D, Pr)], p)
half = pow(2, -1, p)
P1 = [(s + t)*half % p for s, t in zip(S, R)]; P2 = [(s - t)*half % p for s, t in zip(S, R)]
bad = sorted(x for x, (u, v) in rows if sorted((u, v)) != sorted((ev(P1, x, p), ev(P2, x, p))))
lo, hi = sorted([P1, P2])
a2 = f"{p},{g},{off}|{j(lo)}|{j(hi)}|{j(bad)}"
print(len(bad), a2)
open('work/s10/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
