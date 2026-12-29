"""Stage 9: Fractional Press (exact arithmetic decoding) and Resonance Kernel (robust fit + inverse filter)."""
import json, zlib, random
from fractions import Fraction
p = json.load(open('work/s09/r1/press.json'))
w, al = p['weights'], p['alphabet']; T = sum(w); cum = [0]
for x in w: cum.append(cum[-1] + x)
num, den, out = int(p['tag_hex'], 16), 1 << p['denominator_power'], ''
for _ in range(p['length']):
    t = num * T
    i = max(k for k in range(len(w)) if cum[k] * den <= t)
    out += al[i]; num, den = t - cum[i]*den, den * w[i]
assert zlib.crc32(out.encode()) == p['crc32'], 'crc'
a1 = out; print(a1)
c = json.load(open('work/s09/r2/impulse-calibration.json')); s = json.load(open('work/s09/r2/shuffled-ring.json'))
def solve(M):
    M = [[Fraction(v) for v in r] for r in M]; n = len(M)
    for col in range(n):
        piv = next((i for i in range(col, n) if M[i][col]), None)
        if piv is None: return None
        M[col], M[piv] = M[piv], M[col]
        M[col] = [v / M[col][col] for v in M[col]]
        for i in range(n):
            if i != col and M[i][col]:
                f = M[i][col]; M[i] = [a - f*b for a, b in zip(M[i], M[col])]
    return [r[n] for r in M]
tr = c['trials']; rng = random.Random(2)
while True:
    pick = rng.sample(tr, 9)
    sol = solve([x[1:] + [1, y - x[0]] for x, y in pick])
    if not sol or any(v.denominator != 1 for v in sol): continue
    h = [1] + [int(v) for v in sol[:8]]; b = int(sol[8])
    if sum(sum(a*v for a, v in zip(h, x)) + b == y for x, y in tr) >= len(tr) - c['faults']: break
print('kernel', h, 'bias', b)
y = s['samples']; hist = s['history_oldest_first']
for r in range(len(y)):
    seq = y[r:] + y[:r]
    x = list(hist)
    for v in seq:
        x.append(v - b - sum(h[k]*x[-k] for k in range(1, 9)))
        if not 9 <= x[-1] < 127: break
    else:
        m = bytes(x[8:])
        if zlib.crc32(m) == s['message_crc32']:
            a2 = m.decode() + '|' + ','.join(map(str, h + [b])); print('rotation', r, a2)
            break
open('work/s09/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
