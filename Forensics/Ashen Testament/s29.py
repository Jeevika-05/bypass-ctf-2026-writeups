"""Stage 29: Hidden Dendrite (ultrametric tree) and Last Logbook (header digest chain)."""
import json, collections, hashlib
d = json.load(open('work/s29/r1/echo-ranges.json'))
m = collections.defaultdict(collections.Counter)
for a, b, h in d['replicates']: m[tuple(sorted((a, b)))][h] += 1
h = {k: c.most_common(1)[0][0] for k, c in m.items()}
cl = {x: frozenset([x]) for x in d['leaves']}; merges = []
for (a, b), v in sorted(h.items(), key=lambda kv: kv[1]):
    if cl[a] != cl[b]:
        u = cl[a] | cl[b]
        assert all(h[tuple(sorted((x, y)))] == v for x in cl[a] for y in cl[b])
        merges.append((v, sorted(u)))
        for x in u: cl[x] = u
assert len(merges) == len(d['leaves']) - 1 and len({v for v, _ in merges}) == len(merges)
a1 = ';'.join(f"{v}:{','.join(c)}" for v, c in sorted(merges)); print(a1[:200])
base = 'work/s29/r2/'
H = json.load(open(base + 'headers.json'))
off = collections.defaultdict(collections.Counter)
for c in H['clock_calibration']: off[c['medium']][c['raw'] - c['trusted']] += 1
frags = {}
for med in ('amber', 'obsidian'):
    o = off[med].most_common(1)[0][0]
    frags[med] = collections.defaultdict(set)
    for f in json.load(open(base + med + '.json'))['fragments']: frags[med][f['raw_time'] - o].add(f['fragment'])
valid = collections.defaultdict(set)
for hd in H['headers']:
    near = lambda med: {x for t in range(hd['time']-2, hd['time']+3) for x in frags[med].get(t, ())}
    for a in near('amber'):
        for b in near('obsidian'):
            if hashlib.sha256(f"{hd['id']}|{hd['sequence']}|{hd['time']}|{a+b}|{hd['parent']}".encode()).hexdigest() == hd['digest']:
                valid[hd['digest']].add((hd['id'], hd['sequence'], a + b, hd['parent']))
print('valid headers', len(valid))
chain, dg = [], H['terminal']
for seq in range(H['records']-1, -1, -1):
    (rid, s, pay, par), = valid[dg]
    assert s == seq
    chain.append((rid, pay)); dg = par
assert dg == H['genesis']
chain.reverse()
a2 = ','.join(r for r, _ in chain) + '|' + hashlib.sha256(''.join(p for _, p in chain).encode()).hexdigest()
print(a2)
open('work/s29/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
