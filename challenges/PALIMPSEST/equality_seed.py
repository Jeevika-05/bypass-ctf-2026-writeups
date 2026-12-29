import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    seeds = {w for w in stepped if PAR[w] < 0 or PAR[w] not in stepped}
    pt = A(ch); ct = enc(pt, win)
    per = []
    for w in range(10):
        p = PAR[w]
        q = {'win': win[w], 'xin': tr[w][0], 'xout': tr[w][1], 'xw': (tr[w][0] + win[w]) % 26, 'wd': W[w][(tr[w][0] + win[w]) % 26], 'xwo': (tr[w][1] + win[w]) % 26,
             'pt': pt, 'ct': ct, 'zero': 0, 'idx': w, 'pos': PATH.index(w), 'depth': 0 if p < 0 else (1 if PAR[p] < 0 else (2 if PAR[PAR[p]] < 0 else 3))}
        if p >= 0:
            q['pwin'] = win[p]; q['pxin'] = tr[p][0]; q['pxout'] = tr[p][1]
        else:
            q['pwin'] = q['pxin'] = q['pxout'] = 0
        if CH[w]:
            c0 = CH[w][0]
            q['cwin'] = win[c0]; q['cxout'] = tr[c0][1]; q['cxin'] = tr[c0][0]
        else:
            q['cwin'] = q['cxout'] = q['cxin'] = 0
        per.append(q)
    presses.append((per, seeds, stepped))
names = list(presses[0][0][0].keys())
res = []
for a, b in itertools.permutations(names, 2):
    for c in range(26):
        ok = 0; sz = 0
        for per, seeds, stepped in presses:
            S = {w for w in range(10) if (per[w][a] - per[w][b]) % 26 == c}
            sz += len(S)
            ok += bool(S & seeds)
        res.append((ok, -sz, a, b, c))
res.sort(reverse=True)
print('best (presses where some satisfying wheel is a seed; negative mean set size):')
for r in res[:10]: print(r, 'mean |S| =', -r[1] / len(presses))
print('baseline random: seed hit prob ~ |S|/10')
