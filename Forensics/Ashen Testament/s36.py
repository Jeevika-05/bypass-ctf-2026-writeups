"""Stage 36: Clockwork Oracle (VM semantics + inversion) and Trellis Echo (parameter fit + Viterbi)."""
import json, itertools, zlib
c = json.load(open('work/s36/r1/calibration.json')); pg = json.load(open('work/s36/r1/program.json'))
R = c['registers']; tr = c['compound_traces']
ops = sorted({i[0] for t in tr for i in t['instructions']} | {i[0] for i in pg['instructions']})
NAMES = ['XOR', 'ADD', 'ROL', 'SWAP', 'MIX', 'MUL', 'XORMIX']
def step(r, op, a, b, inv=False):
    if op == 'XOR': r[a] ^= b
    elif op == 'ADD': r[a] = (r[a] + (-b if inv else b)) & 255
    elif op == 'ROL':
        k = (-b if inv else b) % 8; r[a] = ((r[a] << k) | (r[a] >> (8 - k))) & 255
    elif op == 'SWAP': r[a], r[b % R] = r[b % R], r[a]
    elif op == 'MIX': r[a] = (r[a] + (-r[b % R] if inv else r[b % R])) & 255
    elif op == 'MUL': r[a] = r[a] * (pow(b | 1, -1, 256) if inv else (b | 1)) & 255
    elif op == 'XORMIX': r[a] ^= r[b % R]
sols = []
for names in itertools.permutations(NAMES, len(ops)):
    m = dict(zip(ops, names)); poss = [set(range(R)) for _ in range(R)]
    for t in tr:
        r = list(bytes.fromhex(t['before']))
        # register operands must be valid, distinct indices
        if any(m[o] in ('SWAP', 'MIX', 'XORMIX') and (b >= R or a == b) for o, a, b in t['instructions']): break
        for o, a, b in t['instructions']: step(r, m[o], a, b)
        ex = bytes.fromhex(t['exported_after'])
        if sorted(r) != sorted(ex): break
        for i in range(R): poss[i] &= {k for k in range(R) if r[k] == ex[i]}
        if not all(poss): break
    else:
        sols.append((m, poss))
print('mappings', len(sols), [len(x) for x in sols[0][1]])
m, poss = sols[0]; order = [min(x) for x in poss]; assert sorted(order) == list(range(R))
r = [0]*R; ex = bytes.fromhex(pg['exported_terminal'])
for i, k in enumerate(order): r[k] = ex[i]
for o, a, b in reversed(pg['instructions']): step(r, m[o], a, b, True)
a1 = f"{bytes(r).hex()}|{','.join(map(str, order))}|{','.join(f'{k}:{m[k]}' for k in ops)}"
print(a1)
k = json.load(open('work/s36/r2/known-experiments.json')); cap = json.load(open('work/s36/r2/capture.json'))
par = lambda x: bin(x).count('1') & 1
samples = [[] for _ in range(3)]
for t in k['training']:
    h = 0
    for i, ch in enumerate(t['input']):
        x = (h << 1) | int(ch); h = x & 15
        for j in range(3): samples[j].append((x, int(t['output'][3*i+j])))
params = []
for j in range(3):
    best = max((sum(par(x & mk) ^ pl == y for x, y in samples[j]), mk, pl) for mk in range(1, 32) for pl in (0, 1))
    print('channel', j, best, len(samples[j])); params.append(best[1:])
enc = [int(ch) for ch in cap['encoded']]; L = len(enc)//3
INF = 10**9; metric = [0] + [INF]*15; back = []
for i in range(L):
    new, bk = [INF]*16, [None]*16
    for h in range(16):
        if metric[h] >= INF: continue
        for b in (0, 1):
            x = (h << 1) | b
            d = sum((par(x & mk) ^ pl) != enc[3*i+j] for j, (mk, pl) in enumerate(params))
            if metric[h] + d < new[x & 15]: new[x & 15], bk[x & 15] = metric[h] + d, (h, b)
    metric = new; back.append(bk)
s, bits = 0, []
for bk in reversed(back):
    s, b = bk[s]; bits.append(b)
bits = bits[::-1][:cap['payload_bytes']*8]
data = bytes(int(''.join(map(str, bits[i:i+8])), 2) for i in range(0, len(bits), 8))
print('errors', metric[0], 'crc', zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], 'big'), data[:-4])
a2 = f"{data[:-4].decode()}|{','.join(str(p[0]) for p in params)}|{''.join(str(p[1]) for p in params)}"
open('work/s36/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
