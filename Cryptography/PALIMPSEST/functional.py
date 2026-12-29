import json, itertools, collections
exec(open('analyze.py').read().split("print('encryption model")[0])
clean = []   # (win, tr, pt, stepped)
for rid, t, ch, win, tr, delta in rows:
    clean.append((win, tr, A(ch), frozenset(w for w in range(10) if delta[w]), f'{rid}.{t}'))
r0 = json.load(open('recon_MAXNEG0.json'))
x = [x for x in r0 if x['nsols'] == 1][0]; s = x['sols'][0]
for t in range(x['len']):
    win = s['wins'][t]; pt = x['pts'][t]
    ct, tr = None, {}
    xx = pt
    for w in PATH:
        xin = xx; xx = (W[w][(xx + win[w]) % 26] - win[w]) % 26; tr[w] = (xin, xx)
    clean.append((win, tr, pt, frozenset(w for w in range(10) if s['deltas'][t][w]), f'S3.{t}'))
print(len(clean), 'clean presses')
def quantities(win, tr, pt):
    q = {'pt': pt, 'ct': tr[PATH[-1]][1]}
    for w in range(10):
        q[f'win{w}'] = win[w]; q[f'xin{w}'] = tr[w][0]; q[f'xout{w}'] = tr[w][1]
        q[f'xw{w}'] = (tr[w][0] + win[w]) % 26
    return q
Q = [quantities(c[0], c[1], c[2]) for c in clean]
names = list(Q[0].keys())
def consistent(keyf, target):
    m = {}
    for q, c in zip(Q, clean):
        k = keyf(q)
        v = target(c)
        if k in m and m[k] != v: return False
        m[k] = v
    return len(m)
targets = {'stepped set': lambda c: c[3], 'min wheel (top/seed)': lambda c: min(c[3], key=lambda w: (PATH.index(w))) if False else tuple(sorted(c[3]))[0]}
for tn, tg in targets.items():
    out = []
    for n in names:
        r = consistent(lambda q: q[n], tg)
        if r: out.append((r, n))
    print(tn, '- single quantity functional with #distinct keys:', sorted(out)[:10])
    out = []
    for a, b in itertools.combinations(names, 2):
        r = consistent(lambda q: (q[a], q[b]), tg)
        if r: out.append((r, a, b))
    out.sort()
    print(tn, '- pairs functional (fewest keys first):', out[:10], 'n =', len(clean))
