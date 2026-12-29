"""Stage 50: Quiet Carrier (from s22) and Exponent Ledger (from s41)."""
import json, array, zlib, hashlib
d = 'work/s50/r1/'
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
    if ok: a1 = data[:32].decode(); break
o = json.load(open('work/s50/r2/observations.json')); p = o['p']
ex = [next(e for e in range(1, 65536, 2) if pow(b, e, p) == v) for b, v in o['calibration']]
a2 = ''.join(chr(pow(t, pow(ex[j % 8], -1, p-1), p)) for j, t in enumerate(o['target']))
print(a2, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s50/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
