import json, itertools, zlib
d = json.load(open('work/pages/p5.json')); c = d['evidence'][0]['json']
prec = c['precedence']; groups = c['groups']
cands = []
for g in groups:
    ms = sorted(g['members'])  # alphabetic rank
    opts = []
    for pos in itertools.permutations(range(24), 4):
        if sum(pos) != g['slot_sum']: continue
        if sum((i + 1) * p for i, p in enumerate(pos)) != g['weighted']: continue
        opts.append(dict(zip(ms, pos)))
    cands.append(opts)
print([len(o) for o in cands])
sols = []
def dfs(i, assign, used):
    if i == len(groups):
        if len(assign) == 24: sols.append(dict(assign))
        return
    for o in cands[i]:
        ps = set(o.values())
        if ps & used: continue
        a2 = {**assign, **o}
        if any(a in a2 and b in a2 and a2[a] >= a2[b] for a, b in prec): continue
        dfs(i + 1, a2, used | ps)
dfs(0, {}, set())
print('solutions', len(sols))
ok = []
for s in sols:
    order = sorted(s, key=s.get)
    if zlib.crc32(','.join(order).encode()) == c['order_crc32']: ok.append(order)
print(len(ok))
ans = ','.join(ok[0]); print(ans); open('work/pages/a5.txt', 'w').write(ans)
