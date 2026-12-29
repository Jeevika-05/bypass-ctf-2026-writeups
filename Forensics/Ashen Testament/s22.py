"""Stage 22: Prism Matrix (chained affine cipher over F31) and Quiet Carrier (despread two overlapping frames)."""
import json, random, array, itertools, zlib, sys
sys.path.append('.')
from gf import solve
d = 'work/s22/r1/'
cal = json.load(open(d + 'calibration.json')); cap = json.load(open(d + 'capture.json')); p = cal['modulus']
perm = [max(range(6), key=lambda i: sum(l['exported'][j] == l['canonical'][i] for l in cal['channel_labels'])) for j in range(6)]
assert sorted(perm) == list(range(6))
S = cal['samples']; need = len(S) - cal['sample_faults']; rng = random.Random(7)
def pred(M, x): return [(sum(a*b for a, b in zip(r[:6], x)) + r[6]) % p for r in M]
while True:
    pick = rng.sample(S, 7)
    M = []
    for j in range(6):
        s = solve([s_['stimulus'] + [1, s_['exported'][j]] for s_ in pick], p)
        if s is None: break
        M.append(s)
    if len(M) == 6 and sum(pred(M, s_['stimulus']) == s_['exported'] for s_ in S) == need: break
bad = sorted(s['id'] for s in S if pred(M, s['stimulus']) != s['exported'])
al = cap['alphabet']; prev = cap['initial_feedback']; text = ''
for y in cap['blocks']:
    z = solve([M[j][:6] + [(y[j] - M[j][6]) % p] for j in range(6)], p)
    text += ''.join(al[(a - b) % p] for a, b in zip(z, prev))
    prev = [0]*6
    for j in range(6): prev[perm[j]] = y[j]
print('crc', zlib.crc32(text.encode()) == cap['crc32'], text)
a1 = text + '|' + ','.join(bad)

d = 'work/s22/r2/'
r = json.load(open(d + 'receiver.json'))
pilot = array.array('h', open(d + 'pilot.i16', 'rb').read()); x = array.array('h', open(d + 'capture.i16', 'rb').read())
def bounds(base, per, chips):
    b = [0]
    for i in range(1, chips + 1): b.append(b[-1] + base + (i % per == 0))
    return b
timing = []
for base in r['base_candidates']:
    for per in r['extra_period_candidates']:
        chips = 0
        while bounds(base, per, chips)[-1] < len(pilot): chips += 1
        b = bounds(base, per, chips)
        score = sum((1 if i % 2 == 0 else -1) * sum(pilot[b[i]:b[i+1]]) for i in range(chips))
        timing.append((abs(score) / sum(map(abs, pilot)), base, per, chips))
timing.sort(reverse=True)
_, base, per, _ = timing[0]
print('timing', timing[:3])
sync = r['sync']; nbits = len(sync) + r['payload_bytes']*14; codes = r['chip_candidates']
B = bounds(base, per, nbits*31)
P = [0]
for v in x: P.append(P[-1] + v)
def bit(start, code, k):
    off = k*31
    return sum(c * (P[start + B[off+i+1]] - P[start + B[off+i]]) for i, c in enumerate(code))
best = []
lo, hi = r['start_interval']
for st in range(lo, hi + 1):
    for ci, code in enumerate(codes):
        v = sum((1 if s == '1' else -1) * bit(st, code, k) for k, s in enumerate(sync))
        best.append((abs(v), st, ci, 1 if v > 0 else -1))
best.sort(reverse=True)
tried, a2 = [], None
for v, st, ci, pol in best:
    if any(ci == c and abs(st - s) < 8 for s, c in tried): continue
    tried.append((st, ci))
    if len(tried) > 8: break
    if st + B[-1] > len(x): continue
    bits = [1 if pol * bit(st, codes[ci], k) > 0 else 0 for k in range(nbits)]
    pay = bits[len(sync):]; n = r['payload_bytes']*2; nib = []
    for w in range(n):
        cw = [pay[col*n + w] for col in range(7)]
        syn = 0
        for i, b in enumerate(cw, 1):
            if b: syn ^= i
        if syn: cw[syn-1] ^= 1
        nib.append(cw[2] << 3 | cw[4] << 2 | cw[5] << 1 | cw[6])
    data = bytes(nib[i] << 4 | nib[i+1] for i in range(0, n, 2))
    ok = int.from_bytes(data[32:], 'big') == zlib.crc32(data[:32])
    print('frame start', st, 'code', ci, 'pol', pol, 'sync ok', ''.join(map(str, bits[:16])) == sync, 'crc', ok, data[:32])
    if ok: a2 = data[:32].decode(); break
open('work/s22/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
