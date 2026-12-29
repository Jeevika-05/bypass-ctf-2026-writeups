# State Echo: Mealy machine from compound traces. First emissions give out[s][i]; later outputs identify states (vote) -> next table; decode recording
import json, sys, collections, zlib, hashlib
ev = {e['name']: e['json'] for e in json.load(open(sys.argv[1]))['observations']}
ct, rec = ev['compound-traces.json'], ev['recording.json']
S, I, tr = ct['states'], ct['input_symbols'], ct['traces']
out = {}
for t in tr:
    k = (t['start'], t['inputs'][0])
    assert out.setdefault(k, t['outputs'][0]) == t['outputs'][0]
assert len(out) == len(S) * len(I)
col = collections.defaultdict(list)   # (input, byte) -> states
for (s, i), b in out.items(): col[(i, b)].append(s)
votes = collections.defaultdict(collections.Counter)
for t in tr:
    path = [t['start']]
    for k in range(1, len(t['inputs'])):
        c = col.get((t['inputs'][k], t['outputs'][k]), [])
        path.append(c[0] if len(c) == 1 else None)
    path.append(t['end'])
    for k in range(len(t['inputs'])):
        if path[k] is not None and path[k + 1] is not None: votes[(path[k], t['inputs'][k])][path[k + 1]] += 1
nxt = {}
for s in S:
    for i in I:
        c = votes[(s, i)]; assert c, (s, i)
        top = c.most_common(2); nxt[(s, i)] = top[0][0]
        if len(top) > 1: print('minor votes', s, i, dict(c))
# decode
st = rec['initial']; stream = ''
for b in rec['encoded']:
    cand = [i for i in I if out[(st, i)] == b]; assert len(cand) == 1, (st, b)
    stream += cand[0]; st = nxt[(st, cand[0])]
print('final state', st, 'terminal', rec['terminal'], 'crc ok', zlib.crc32(stream.encode()) == rec['crc32'])
assert st == rec['terminal']
table = '\n'.join(f'{s},{i},{out[(s, i)]},{nxt[(s, i)]}' for s in sorted(S) for i in I)
ans = stream + '|' + hashlib.sha256(table.encode()).hexdigest(); print(ans)
open(sys.argv[2], 'w').write(ans)
