"""Stage 11: State Bus (table decode) and Rational Refraction (rational Berlekamp-Welch)."""
import json, hashlib, sys
sys.path.append('.')
from gf import *
o = json.load(open('work/s11/r1/observations.json'))
inv = {(s, out): (i, n) for s, i, out, n in o['probes']}
s, msg = 0, []
for out in o['target']:
    i, s = inv[s, out]; msg.append(i)
a1 = ''.join(map(str, msg))
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
f = json.load(open('work/s11/r2/fractional.json')); p = f['prime']
nd, dd, e = f['numerator_degree'], f['denominator_degree'], f['faults']
rows = [[pow(x, i, p) for i in range(nd+e+1)] + [-y*pow(x, i, p) for i in range(dd+e)] + [y*pow(x, dd+e, p)] for x, y in f['rows']]
sol = solve(rows, p)
Q, DE = sol[:nd+e+1], sol[nd+e+1:] + [1]
G = gcd_poly(DE, Q, p)
N, D = divmod_poly(trim(Q), G, p)[0], divmod_poly(DE, G, p)[0]
assert len(N) == nd+1 and len(D) == dd+1 and D[-1] == 1
bad = sorted(x for x, y in f['rows'] if ev(N, x, p) != y*ev(D, x, p) % p)
j = lambda v: ','.join(map(str, v))
a2 = f'{j(N)}|{j(D)}|{j(bad)}'
print(len(bad), a2)
open('work/s11/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
