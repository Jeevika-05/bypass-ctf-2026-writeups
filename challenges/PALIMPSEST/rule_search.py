import json, itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
nW = 10
def quantities(w, win, tr):
    """numeric quantities relating to wheel w (None if not applicable)"""
    p = PAR[w]
    q = {'win': win[w], 'xin': tr[w][0], 'xout': tr[w][1], 'xw': (tr[w][0] + win[w]) % 26, 'wired': W[w][(tr[w][0] + win[w]) % 26]}
    if p >= 0:
        q.update({'pwin': win[p], 'pxin': tr[p][0], 'pxout': tr[p][1], 'pxw': (tr[p][0] + win[p]) % 26, 'pwired': W[p][(tr[p][0] + win[p]) % 26]})
    return q
def sets_for(w):
    p = PAR[w]
    z = {'E[w]': w}
    if p >= 0: z['E[p]'] = p
    if p >= 0 and PAR[p] >= 0: z['E[gp]'] = PAR[p]
    z['E[root]'] = 0
    return z
samples = []   # (features dict, label)
for rid, t, ch, win, tr, delta in rows:
    for w in range(nW):
        qs = quantities(w, win, tr)
        feats = {}
        for qn, qv in qs.items():
            for zn, zw in sets_for(w).items():
                feats[f'{qn} in {zn}'] = qv in ENG[zw]
        # sibling / children
        kids = CH[w]
        for qn in ('win', 'xin', 'xout', 'xw', 'wired'):
            if kids:
                feats[f'any child {qn} in E[child]'] = any((quantities(c, win, tr)[qn] in ENG[c]) for c in kids)
                feats[f'all child {qn} in E[child]'] = all((quantities(c, win, tr)[qn] in ENG[c]) for c in kids)
        feats['is_root'] = PAR[w] < 0
        feats['is_leaf'] = not CH[w]
        samples.append((rid, t, w, feats, delta[w] != 0))
names = sorted({k for s in samples for k in s[3]})
for s in samples:
    for n in names: s[3].setdefault(n, False)
y = [s[4] for s in samples]
print(len(samples), 'samples', sum(y), 'positives', len(names), 'features')
def acc(fn):
    return sum(1 for s in samples if fn(s[3]) == s[4])
best = []
for n in names:
    a = acc(lambda f: f[n]); best.append((a, n)); best.append((acc(lambda f: not f[n]), 'NOT ' + n))
best.sort(reverse=True); print('single', best[:5])
two = []
for a, b in itertools.combinations(names, 2):
    for opn, op in (('and', lambda x, y_: x and y_), ('or', lambda x, y_: x or y_), ('xor', lambda x, y_: x != y_), ('a&!b', lambda x, y_: x and not y_), ('!a&b', lambda x, y_: (not x) and y_)):
        c = sum(1 for s in samples if op(s[3][a], s[3][b]) == s[4])
        two.append((c, opn, a, b))
two.sort(reverse=True)
print('two-feature best', len(samples), two[:8])
