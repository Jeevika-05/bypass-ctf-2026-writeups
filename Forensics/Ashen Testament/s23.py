"""Stage 23: Circular Multiplication (solve kernel over F257) and Rotated Bit Bus."""
import json, hashlib, struct, sys
sys.path.append('.')
from gf import solve
o = json.load(open('work/s23/r1/observations.json')); p = o['p']
rows = [[x[(n-i) % 17] for i in range(17)] + [y[n]] for x, y in o['probes'] for n in range(17)]
k = solve(rows, p); assert k is not None
out = []
for y in o['target']:
    x = solve([[k[(n-i) % p and (n-i) % 17] if False else k[(n-i) % 17] for i in range(17)] + [y[n]] for n in range(17)], p); out += x
a1 = bytes(out).rstrip(b'\0').decode()
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
b = json.load(open('work/s23/r2/observations.json')); pr = b['probes']
src = []
for j in range(32):
    sc = max((max(c, len(pr) - c), i, int(c < len(pr) - c)) for i in range(32) for c in [sum((x >> i & 1) == (y >> j & 1) for x, y in pr)])
    src.append(sc[1:])
assert len({i for i, _ in src}) == 32
data = b''.join(struct.pack('<I', sum(((y >> j & 1) ^ m) << i for j, (i, m) in enumerate(src))) for y in b['target'])
a2 = data.rstrip(b'\0').decode()
print(a2, hashlib.sha256(a2.encode()).hexdigest() == b['answer_sha256'])
open('work/s23/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
