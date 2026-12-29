import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
def base(w, win, tr, delta):
    p = PAR[w]
    q = {'win': win[w], 'xin': tr[w][0], 'xout': tr[w][1], 'xw': (tr[w][0] + win[w]) % 26, 'wired': W[w][(tr[w][0] + win[w]) % 26], 'one': 0}
    if p >= 0:
        q.update({'pwin': win[p], 'pwin_new': (win[p] + delta[p]) % 26, 'pxin': tr[p][0], 'pxout': tr[p][1], 'pxw': (tr[p][0] + win[p]) % 26,
                  'pwired': W[p][(tr[p][0] + win[p]) % 26]})
    return q
def exprs(q):
    out = {}
    for k, v in q.items(): out[k] = v
    for (ka, va), (kb, vb) in itertools.combinations(q.items(), 2):
        out[f'{ka}+{kb}'] = (va + vb) % 26
        out[f'{ka}-{kb}'] = (va - vb) % 26
        out[f'{kb}-{ka}'] = (vb - va) % 26
    return out
cascade = []; seedsamp = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for w in range(10):
        p = PAR[w]
        if p < 0: continue
        q = base(w, win, tr, delta)
        ex = exprs(q)
        rec = (ex, w, p, delta[w] != 0)
        (cascade if p in stepped else seedsamp).append(rec)
def score(samples, ename, zsel):
    ok = 0
    for ex, w, p, lab in samples:
        if ename not in ex: return -1
        z = {'w': w, 'p': p, 'root': 0}[zsel]
        ok += ((ex[ename] in ENG[z]) == lab)
    return ok
for nm, samples in (('CASCADE (parent stepped)', cascade), ('SEED/IDLE (parent idle)', seedsamp)):
    names = set(samples[0][0].keys())
    res = []
    for en in names:
        for zs in ('w', 'p', 'root'):
            sc = score(samples, en, zs)
            res.append((sc, en, zs)); res.append((len(samples) - sc, 'NOT ' + en, zs))
    res.sort(reverse=True)
    pos = sum(1 for s in samples if s[3])
    print(nm, 'n =', len(samples), 'positives =', pos, 'baseline', max(pos, len(samples) - pos))
    print(res[:8])
