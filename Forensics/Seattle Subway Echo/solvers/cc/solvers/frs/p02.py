import json, collections, hashlib, itertools
d = json.load(open('work/pages/p2.json'))
ev = {e['name']: e['json'] for e in d['evidence']}
A, O, Hd = ev['amber.json']['fragments'], ev['obsidian.json']['fragments'], ev['headers.json']
print({k: v for k, v in Hd.items() if k not in ('headers', 'clock_calibration')})
off = {}
for m in ('amber', 'obsidian'):
    l = [c['raw'] - c['trusted'] for c in Hd['clock_calibration'] if c['medium'] == m]
    c = collections.Counter(l).most_common(2); print(m, c, len(l)); off[m] = c[0][0]
for f in A: f['t'] = f['raw_time'] - off['amber']
for f in O: f['t'] = f['raw_time'] - off['obsidian']
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
valid = []
for h in Hd['headers']:
    ca = [f for f in A if abs(f['t'] - h['time']) <= 2]
    co = [f for f in O if abs(f['t'] - h['time']) <= 2]
    for a in ca:
        for o in co:
            p = a['fragment'] + o['fragment']
            if sha(f"{h['id']}|{h['sequence']}|{h['time']}|{p}|{h['parent']}") == h['digest']:
                valid.append((h, p))
print('headers', len(Hd['headers']), 'valid', len(valid))
by_digest = collections.defaultdict(list)
seen=set()
for h, p in valid:
    if (h['digest'],p) in seen: continue
    seen.add((h['digest'],p))
    by_digest[h['digest']].append((h, p))
# walk back from terminal
for k,v in by_digest.items():
    if len(v)>1: print("MULTI",k[:10],[(h["id"],h["sequence"],h["time"],p) for h,p in v])
chain = []; cur = Hd['terminal']
while cur != Hd['genesis']:
    c = by_digest[cur]; assert len(c) == 1, (cur, len(c))
    chain.append(c[0]); cur = c[0][0]['parent']
chain.reverse()
print(len(chain), [h['sequence'] for h, p in chain])
assert [h['sequence'] for h, p in chain] == list(range(42))
ids = ','.join(h['id'] for h, p in chain)
ans = ids + '|' + hashlib.sha256(''.join(p for h, p in chain).encode()).hexdigest()
print(ans); open('work/pages/a2.txt', 'w').write(ans)
