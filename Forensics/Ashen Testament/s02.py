"""Stage 2: Fragmented Seating (brute force) and Residue Mirror (roots + CRT)."""
import json, itertools, hashlib, math
s = json.load(open('work/s02/r1/seating.json'))
idx = {n: i for i, n in enumerate(s['names'])}
cons = [(idx[c['a']], idx[c['b']], c['kind'], c['value']) for c in s['constraints']]
def ok(pos):
    for a, b, k, v in cons:
        d = abs(pos[a] - pos[b])
        if k == 'distance' and d != v: return False
        if k == 'before' and not pos[a] < pos[b]: return False
        if k == 'parity' and d % 2 != v: return False
        if k == 'gap' and d < v: return False
    return True
sols = [p for p in itertools.permutations(range(10)) if ok(p)]
print('seating solutions', len(sols))
a1 = ','.join(n for _, n in sorted((sols[0][i], n) for n, i in idx.items()))
o = json.load(open('work/s02/r2/observations.json'))
choice = []
for p, rs, rp, a, b, qt, ct in o['rows']:
    roots = [v for v in range(p) if (v*v - rs*v + rp) % p == 0]
    good = [v for v in roots if (a*v*v + b*v) % p == qt and (v**3 + 3*v + 5) % p == ct] or roots
    choice.append((p, good))
M = math.prod(p for p, _ in choice)
for vs in itertools.product(*[g for _, g in choice]):
    X = sum(v * (M // p) * pow(M // p, -1, p) for v, (p, _) in zip(vs, choice)) % M
    if X < 2**105 and hashlib.sha256(str(X).encode()).hexdigest() == o['answer_sha256']:
        a2 = str(X); break
print([len(g) for _, g in choice])
print(a1); print(a2)
open('work/s02/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
