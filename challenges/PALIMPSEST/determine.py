import itertools, collections
exec(open('analyze.py').read().split("print('encryption model")[0])
samples = []
for rid, t, ch, win, tr, delta in rows:
    for w in range(10):
        p = PAR[w]
        f = {}
        f['win∈E'] = win[w] in ENG[w]
        f['xin∈E'] = tr[w][0] in ENG[w]
        f['xout∈E'] = tr[w][1] in ENG[w]
        f['xw∈E'] = ((tr[w][0] + win[w]) % 26) in ENG[w]
        f['wd∈E'] = W[w][(tr[w][0] + win[w]) % 26] in ENG[w]
        f['xwo∈E'] = ((tr[w][1] + win[w]) % 26) in ENG[w]
        if p >= 0:
            f['pwin∈E[p]'] = win[p] in ENG[p]
            f['pxin∈E[p]'] = tr[p][0] in ENG[p]
            f['pxout∈E[p]'] = tr[p][1] in ENG[p]
            f['pxw∈E[p]'] = ((tr[p][0] + win[p]) % 26) in ENG[p]
            f['pwd∈E[p]'] = W[p][(tr[p][0] + win[p]) % 26] in ENG[p]
            f['pwin∈E[w]'] = win[p] in ENG[w]
            f['win∈E[p]'] = win[w] in ENG[p]
            f['xin∈E[p]'] = tr[w][0] in ENG[p]
            f['xout∈E[p]'] = tr[w][1] in ENG[p]
        else:
            for k in ('pwin∈E[p]', 'pxin∈E[p]', 'pxout∈E[p]', 'pxw∈E[p]', 'pwd∈E[p]', 'pwin∈E[w]', 'win∈E[p]', 'xin∈E[p]', 'xout∈E[p]'): f[k] = False
        f['root'] = p < 0
        d = delta[w]; d = 0 if d == 0 else (1 if d == 1 else -1)
        samples.append((f, d, w, rid, t))
names = list(samples[0][0].keys())
print(len(samples), 'samples;', len(names), 'boolean features')
best = []
for size in (1, 2, 3, 4):
    for combo in itertools.combinations(names, size):
        cells = collections.defaultdict(collections.Counter)
        for f, d, *_ in samples:
            cells[tuple(f[c] for c in combo)][d] += 1
        conflicts = sum(sum(c.values()) - max(c.values()) for c in cells.values())
        best.append((conflicts, size, combo))
best.sort()
for b in best[:8]: print(b)
# baseline: conflicts if predicting 0 always
print('baseline (always 0) conflicts:', sum(1 for s in samples if s[1] != 0))
