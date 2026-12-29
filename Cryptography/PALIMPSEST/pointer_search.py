import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    seeds = {w for w in stepped if PAR[w] < 0 or PAR[w] not in stepped}
    pt = A(ch); ct = enc(pt, win)
    q = {'pt': pt, 'ct': ct, 'sumwin': sum(win), 'sumxin': sum(tr[w][0] for w in range(10)), 'sumxout': sum(tr[w][1] for w in range(10)),
         'sumxw': sum((tr[w][0] + win[w]) % 26 for w in range(10)), 'sumwired': sum(W[w][(tr[w][0] + win[w]) % 26] for w in range(10)),
         'xorwin': 0, 'pt+ct': pt + ct, 'ct-pt': ct - pt, 'pt*ct': pt * ct, 't': t}
    for v in win: q['xorwin'] ^= v
    for w in range(10):
        q[f'win{w}'] = win[w]; q[f'xin{w}'] = tr[w][0]; q[f'xout{w}'] = tr[w][1]
    # pairwise sums of window values for adjacent wheels
    for a, b in itertools.combinations(range(10), 2):
        q[f'win{a}+win{b}'] = win[a] + win[b]
        q[f'xout{a}+xout{b}'] = tr[a][1] + tr[b][1]
    presses.append((rid, t, seeds, stepped, q))
names = list(presses[0][4].keys())
hits = []
for n in names:
    for m in (10, 26, 9, 11, 8, 12, 13, 7):
        for a in range(1, m):
            for c in range(m):
                for mapname, mp in (('wheel', lambda k: k % 10), ('path', lambda k: PATH[k % 10])):
                    if all(mp((a * p[4][n] + c) % m) in p[2] for p in presses):
                        hits.append((n, m, a, c, mapname))
print('seed pointer hits:', hits[:20], len(hits))
# also: seed in stepped set (any stepped wheel) as pointer target
hits2 = []
for n in names:
    for m in (10, 26):
        for a in range(1, m):
            for c in range(m):
                for mapname, mp in (('wheel', lambda k: k % 10), ('path', lambda k: PATH[k % 10])):
                    if all(mp((a * p[4][n] + c) % m) in p[3] for p in presses):
                        hits2.append((n, m, a, c, mapname))
print('any-stepped pointer hits:', hits2[:20], len(hits2))
