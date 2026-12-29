"""Stage 20: Residue Chronicle (CRT with faults) and Composite Register (affine map over F257)."""
import json, itertools, math, hashlib, sys, random
sys.path.append('.')
from gf import solve
cap = json.load(open('work/s20/r1/captures.json')); cal = json.load(open('work/s20/r1/channel-calibration.json'))
res = {}
for ch in cal['channels']:
    p, tv = ch['modulus'], ch['test_vectors']
    for (x1, y1), (x2, y2) in itertools.combinations(tv, 2):
        if (x1-x2) % p == 0: continue
        g = (y1-y2)*pow(x1-x2, -1, p) % p; b = (y1 - g*x1) % p
        if g and sum((g*x+b) % p == y for x, y in tv) >= len(tv) - 2: break
    c = next(r['captured'] for r in cap['records'] if r['channel'] == ch['channel'])
    res[ch['channel']] = (p, (c - b)*pow(g, -1, p) % p)
names = sorted(res)
for bad in itertools.combinations(names, cap['faults']):
    good = [res[n] for n in names if n not in bad]
    M = math.prod(p for p, _ in good)
    N = sum(r*(M//p)*pow(M//p, -1, p) for p, r in good) % M
    if N < 2**cap['bit_limit'] and hashlib.sha256(N.to_bytes(19, 'big')).hexdigest() == cap['sha256']: break
a1 = f"{N}|{','.join(sorted(n for n in names if res[n][1] != N % res[n][0]))}"
print(a1)
o = json.load(open('work/s20/r2/observations.json')); p = o['p']; rng = random.Random(5); rows = []
for i in range(6):
    eqs = [x + [1, y[i]] for x, y in o['probes']]
    while True:
        s = solve(rng.sample(eqs, 7), p)
        if s and sum((sum(a*b for a, b in zip(e[:7], s)) - e[7]) % p == 0 for e in eqs) >= len(eqs) - 5: break
    rows.append(s)
out = []
for y in o['target']:
    x = solve([rows[i][:6] + [(y[i] - rows[i][6]) % p] for i in range(6)], p); out += x
a2 = bytes(out).rstrip(b'\0').decode()
print(repr(a2), hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s20/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
