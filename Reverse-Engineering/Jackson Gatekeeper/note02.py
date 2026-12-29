#!/usr/bin/env python3
"""Note 2: infer a Mealy machine from noisy compound traces and decode the recording."""
import json, zlib, hashlib, collections
d = json.load(open('work/page02.txt'))
ev = {e['name']: e['json'] for e in d['evidence']}
ct, rec = ev['compound-traces.json'], ev['recording.json']
S, A, T = ct['states'], ct['input_symbols'], ct['traces']

O = {}
for t in T:
    k = (t['start'], t['inputs'][0])
    assert O.get(k, t['outputs'][0]) == t['outputs'][0]
    O[k] = t['outputs'][0]
assert len(O) == len(S) * len(A), len(O)

N, votes = {}, collections.defaultdict(collections.Counter)
for t in T:
    k = (t['start'], t['inputs'][0])
    for s in S:
        votes[k][s] += O[s, t['inputs'][1]] == t['outputs'][1]
for k, c in votes.items():
    top = c.most_common(2)
    print(k, top) if top[0][1] == top[1][1] else None
    N[k] = top[0][0]

good = collections.Counter()
for t in T:
    s, ok = t['start'], True
    for i, (a, o) in enumerate(zip(t['inputs'], t['outputs'])):
        if i != 1 and O[s, a] != o:
            ok = False
        s = N[s, a]
    good[ok and s == t['end']] += 1
print('traces consistent (ignoring 2nd byte):', dict(good))

s, out = rec['initial'], ''
for byte in rec['encoded']:
    a, = [a for a in A if O[s, a] == byte]
    out += a
    s = N[s, a]
print('end', s, rec['terminal'], 'crc', zlib.crc32(out.encode()), rec['crc32'])
assert s == rec['terminal'] and zlib.crc32(out.encode()) == rec['crc32']
table = '\n'.join(f'{s},{a},{O[s,a]},{N[s,a]}' for s in S for a in A)
ans = out + '|' + hashlib.sha256(table.encode()).hexdigest()
print(ans)
open('work/answer02.txt', 'w').write(ans)
