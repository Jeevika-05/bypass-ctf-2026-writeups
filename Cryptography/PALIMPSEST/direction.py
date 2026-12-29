exec(open('analyze.py').read().split("print('encryption model")[0])
ev = []
for rid, t, ch, win, tr, delta in rows:
    for w in range(10):
        if delta[w]:
            d = 1 if delta[w] == 1 else -1
            p = PAR[w]
            ev.append(dict(id=f'{rid}.{t}', w=w, d=d, win=win[w], xin=tr[w][0], xout=tr[w][1], xw=(tr[w][0] + win[w]) % 26, wd=W[w][(tr[w][0] + win[w]) % 26],
                           pwin=win[p] if p >= 0 else None, pt=A(ch), t=t, eng=win[w] in ENG[w], new_eng=((win[w] + d) % 26) in ENG[w],
                           xin_in=tr[w][0] in ENG[w], xout_in=tr[w][1] in ENG[w], xw_in=((tr[w][0] + win[w]) % 26) in ENG[w], wd_in=W[w][(tr[w][0] + win[w]) % 26] in ENG[w]))
neg = [e for e in ev if e['d'] < 0]; pos = [e for e in ev if e['d'] > 0]
print(len(pos), 'forward steps,', len(neg), 'backward')
for e in neg: print('NEG', e)
# for each simple boolean/numeric predicate, report ones that hold on both negatives and few positives
import itertools
preds = {}
for k in ('eng', 'new_eng', 'xin_in', 'xout_in', 'xw_in', 'wd_in'):
    preds[k] = lambda e, k=k: e[k]; preds['not ' + k] = lambda e, k=k: not e[k]
for k in ('win', 'xin', 'xout', 'xw', 'wd', 'pt', 't'):
    preds[k + ' even'] = lambda e, k=k: e[k] % 2 == 0; preds[k + ' odd'] = lambda e, k=k: e[k] % 2 == 1
    for m in (3, 4):
        for r in range(m):
            preds[f'{k}%{m}=={r}'] = lambda e, k=k, m=m, r=r: e[k] % m == r
    preds[k + '>13'] = lambda e, k=k: e[k] > 13; preds[k + '<=13'] = lambda e, k=k: e[k] <= 13
for k1, k2 in itertools.permutations(('win', 'xin', 'xout', 'xw', 'wd', 'pt'), 2):
    preds[f'{k1}>{k2}'] = lambda e, k1=k1, k2=k2: e[k1] > e[k2]
out = []
for n, f in preds.items():
    a = sum(f(e) for e in neg); b = sum(f(e) for e in pos)
    if a == len(neg): out.append((b, n))
out.sort(); print('predicates true on both negatives, # positives also true:', out[:12], ' (of', len(pos), 'positives)')
