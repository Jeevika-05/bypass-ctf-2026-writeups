import json, itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    seeds = [w for w in stepped if PAR[w] < 0 or PAR[w] not in stepped]
    pt = A(ch)
    ct = enc(pt, win)
    q = {'pt': pt, 'ct': ct, 'sumwin': sum(win), 't': t}
    for w in range(10):
        q[f'win{w}'] = win[w]; q[f'xin{w}'] = tr[w][0]; q[f'xout{w}'] = tr[w][1]; q[f'xw{w}'] = (tr[w][0] + win[w]) % 26
        q[f'wired{w}'] = W[w][(tr[w][0] + win[w]) % 26]
    q['xorwin'] = 0
    for v in win: q['xorwin'] ^= v
    q['pt+ct'] = pt + ct; q['pt-ct'] = (pt - ct) % 26
    presses.append((rid, t, seeds, q, stepped))
print([(p[0], p[1], p[2]) for p in presses])
names = list(presses[0][3].keys())
hits = []
for n in names:
    for a in range(1, 10):
        for c in range(10):
            ok = all(((a * p[3][n] + c) % 10) in p[2] for p in presses)
            if ok: hits.append((n, a, c))
print('seed == (a*q+c)%10 hits:', hits)
# set-valued: seed in {w : feature(w)} for per-wheel features, requiring the seed be in the set for all presses, report smallest average set size
perwheel = {
    'win in E': lambda w, win, tr: win[w] in ENG[w],
    'xin in E': lambda w, win, tr: tr[w][0] in ENG[w],
    'xout in E': lambda w, win, tr: tr[w][1] in ENG[w],
    'xw in E': lambda w, win, tr: ((tr[w][0] + win[w]) % 26) in ENG[w],
    'wired in E': lambda w, win, tr: W[w][(tr[w][0] + win[w]) % 26] in ENG[w],
    'win in E[parent]': lambda w, win, tr: PAR[w] >= 0 and win[w] in ENG[PAR[w]],
    'xin in E[parent]': lambda w, win, tr: PAR[w] >= 0 and tr[w][0] in ENG[PAR[w]],
    'xout in E[parent]': lambda w, win, tr: PAR[w] >= 0 and tr[w][1] in ENG[PAR[w]],
}
for fn, f in perwheel.items():
    allin = True; sizes = []
    for (rid, t, seeds, q, stepped), (r2, t2, ch, win, tr, delta) in zip(presses, rows):
        S = {w for w in range(10) if f(w, win, tr)}
        sizes.append(len(S))
        if not set(seeds) <= S: allin = False
    print(f'{fn:20s} seed always inside set: {allin}  mean set size {sum(sizes) / len(sizes):.1f}')
