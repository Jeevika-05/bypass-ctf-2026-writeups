import itertools, collections
exec(open('analyze.py').read().split("print('encryption model")[0])
import json
samples = []
for rid, t, ch, win, tr, delta in rows:
    samples.append((win, tr, delta))
r0 = json.load(open('recon_MAXNEG0.json'))
x = [x for x in r0 if x['nsols'] == 1][0]; s = x['sols'][0]
for t in range(x['len']):
    win = s['wins'][t]; pt = x['pts'][t]; tr = {}; xx = pt
    for w in PATH:
        xin = xx; xx = (W[w][(xx + win[w]) % 26] - win[w]) % 26; tr[w] = (xin, xx)
    samples.append((win, tr, [d for d in s['deltas'][t]]))
def sg(d): return 0 if d == 0 else (1 if d in (1,) else -1)
cases = []
for win, tr, delta in samples:
    st = {w for w in range(10) if delta[w]}
    for v in st:
        p = PAR[v]
        if p < 0: continue
        newv = (win[v] + sg(delta[v] if delta[v] < 2 else -1)) % 26
        f = {'old_v∈E[v]': win[v] in ENG[v], 'new_v∈E[v]': newv in ENG[v], 'old_v∈E[p]': win[v] in ENG[p], 'new_v∈E[p]': newv in ENG[p],
             'old_p∈E[p]': win[p] in ENG[p], 'old_p∈E[v]': win[p] in ENG[v],
             'xin_v∈E[v]': tr[v][0] in ENG[v], 'xout_v∈E[v]': tr[v][1] in ENG[v], 'xin_v∈E[p]': tr[v][0] in ENG[p], 'xout_v∈E[p]': tr[v][1] in ENG[p],
             'xin_p∈E[p]': tr[p][0] in ENG[p], 'xout_p∈E[p]': tr[p][1] in ENG[p],
             'v_is_first_child': CH[p][0] == v}
        cases.append((f, p in st, v, p))
print(len(cases), 'cases; parent stepped in', sum(c[1] for c in cases))
names = list(cases[0][0].keys())
res = []
for k in (1, 2, 3):
    for combo in itertools.combinations(names, k):
        cells = collections.defaultdict(collections.Counter)
        for f, lab, v, p in cases: cells[tuple(f[c] for c in combo)][lab] += 1
        conf = sum(sum(c.values()) - max(c.values()) for c in cells.values())
        res.append((conf, combo))
res.sort()
print(res[:8])
