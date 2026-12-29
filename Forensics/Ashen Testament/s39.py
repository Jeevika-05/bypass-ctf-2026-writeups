"""Stage 39: Fragment Pool (reassemble + chain) and Unwritten Parities (GF(2) solve)."""
import json, zlib, hashlib, collections, itertools, sys
sys.path.append('.')
from gf import solve
o = json.load(open('work/s39/r1/observations.json'))
fr = collections.defaultdict(lambda: collections.defaultdict(set))
for h in o['pages']:
    b = bytes.fromhex(h)
    if zlib.crc32(b[:-4]) != int.from_bytes(b[-4:], 'little'): continue
    fr[int.from_bytes(b[:4], 'little'), b[5]][b[4]].add(b[6:-4])
recs = {}
for (fid, n), parts in fr.items():
    if set(parts) != set(range(n)): continue
    for combo in itertools.product(*(parts[i] for i in range(n))):
        f = b''.join(combo)
        if len(f) == 38 and zlib.crc32(f[:-4]) == int.from_bytes(f[-4:], 'little') and hashlib.blake2s(f[:22], digest_size=12).digest() == f[22:34]:
            recs[f[22:34]] = (int.from_bytes(f[:2], 'little'), f[2:14], f[14:22])
chain, dg = [], bytes.fromhex(o['terminal'])
while dg != bytes(12):
    seq, parent, payload = recs[dg]; chain.append((seq, payload)); dg = parent
chain.reverse(); print(len(recs), [s for s, _ in chain])
a1 = b''.join(p for _, p in chain).decode(); print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s39/r2/parity-card.json')); n = q['width']**2
par = q['parities']
print(str(par[0])[:200])
rows = []
for p in par:
    cells, val = (p['cells'], p.get('parity', p.get('value', p.get('xor')))) if isinstance(p, dict) else (p[0], p[1])
    rows.append([1 if i in cells else 0 for i in range(n)] + [val])
for k, v in q['known'].items(): rows.append([1 if i == int(k) else 0 for i in range(n)] + [v])
x = solve(rows, 2)
a2 = ''.join(map(str, x)); print(zlib.crc32(a2.encode()) == q['checksum'])
open('work/s39/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
