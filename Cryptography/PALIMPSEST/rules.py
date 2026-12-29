import json, itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
feats = {}
def F(w, win, tr):
    d = {}
    p = PAR[w]
    d['win_in_E[w]'] = win[w] in ENG[w]
    d['xin_in_E[w]'] = tr[w][0] in ENG[w]
    d['xout_in_E[w]'] = tr[w][1] in ENG[w]
    d['(xin+win)_in_E[w]'] = ((tr[w][0] + win[w]) % 26) in ENG[w]
    d['wired_in_E[w]'] = W[w][(tr[w][0] + win[w]) % 26] in ENG[w]
    if p >= 0:
        d['win[p]_in_E[p]'] = win[p] in ENG[p]
        d['win[p]_in_E[w]'] = win[p] in ENG[w]
        d['win[w]_in_E[p]'] = win[w] in ENG[p]
        d['xin[p]_in_E[p]'] = tr[p][0] in ENG[p]
        d['xout[p]_in_E[p]'] = tr[p][1] in ENG[p]
        d['xout[p]_in_E[w]'] = tr[p][1] in ENG[w]
        d['xin[w]_in_E[p]'] = tr[w][0] in ENG[p]
        d['(xin+win)[p]_in_E[p]'] = ((tr[p][0] + win[p]) % 26) in ENG[p]
    return d
import collections
# seeds: stepped wheels whose parent didn't step (or root); non-seed candidates: non-stepped wheels whose parent didn't step
seedstats = collections.defaultdict(lambda: collections.Counter())
casc = collections.defaultdict(lambda: collections.Counter())
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for w in range(10):
        p = PAR[w]
        f = F(w, win, tr)
        if p < 0 or p not in stepped:
            for k, v in f.items(): seedstats[k][(v, w in stepped)] += 1
        else:
            for k, v in f.items(): casc[k][(v, w in stepped)] += 1
print('== wheels whose parent did NOT step (seed or idle): feature -> counts (feature, stepped)')
for k, c in seedstats.items(): print(f'{k:24s}', dict(c))
print('== wheels whose parent DID step (cascade?)')
for k, c in casc.items(): print(f'{k:24s}', dict(c))
print('cascade samples:', sum(sum(c.values()) for c in [casc['win_in_E[w]']]))
