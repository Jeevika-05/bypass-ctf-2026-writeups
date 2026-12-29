"""Walk the HIX2 hash chain and show the payloads on it (and at the tail)."""
import pickle, collections
p = pickle.load(open('work/chain.pkl', 'rb'))
hix = p['hix']
by = {r['dig']: r for r in hix}
kids = collections.defaultdict(list)
for r in hix: kids[r['prev']].append(r)
top = max(r['seq'] for r in hix)
for tail in [r for r in hix if r['seq'] == top]:
    print('tail', tail['id'].hex(), tail['tick'], tail['found'][0][0])
cur = by[[r for r in hix if r['seq'] == top][0]['prev']]
path = []
while cur:
    path.append(cur); cur = by.get(cur['prev'])
for r in path[::-1]:
    pl = r['found'][0][0]
    print(r['seq'], r['tick'], r['id'].hex(), pl[:1], pl[1:3].hex(), pl[3:], len({f[0] for f in r['found']}))
import zlib
ds = sorted((r['found'][0][0] for r in path if r['found'][0][0][:1] == b'D'), key=lambda b: b[1])
z = b''.join(b[3:3+b[2]] for b in ds)
print('DISPATCH:', zlib.decompress(z))
open('work/dispatch.bin', 'wb').write(zlib.decompress(z))
