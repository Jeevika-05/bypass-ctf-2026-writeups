import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
orders = {'path': PATH, 'path_rev': PATH[::-1], 'idx': list(range(10)), 'idx_rev': list(range(9, -1, -1)),
          'bfs': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 'dfs': [0, 1, 3, 7, 8, 4, 9, 2, 5, 6], 'dfs_rev': [0, 2, 6, 5, 1, 4, 9, 3, 8, 7], 'post': [7, 8, 3, 9, 4, 1, 5, 6, 2, 0], 'post_rev': [0, 2, 6, 5, 1, 4, 9, 3, 8, 7][::-1]}
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    seeds = {w for w in stepped if PAR[w] < 0 or PAR[w] not in stepped}
    presses.append((win, tr, delta, stepped, seeds, ch))
def conds():
    qs = {'win': lambda w, win, tr: win[w], 'xin': lambda w, win, tr: tr[w][0], 'xout': lambda w, win, tr: tr[w][1],
          'xw': lambda w, win, tr: (tr[w][0] + win[w]) % 26, 'wired': lambda w, win, tr: W[w][(tr[w][0] + win[w]) % 26],
          'xwo': lambda w, win, tr: (tr[w][1] + win[w]) % 26}
    for qn, q in qs.items():
        for zs in ('self', 'parent', 'root'):
            for neg in (False, True):
                yield (qn, zs, neg), (lambda q, zs, neg: lambda w, win, tr: ((((q(w, win, tr) in ENG[{'self': w, 'parent': max(PAR[w], 0), 'root': 0}[zs]])) != neg)))(q, zs, neg)
found = []
for (cn, f) in conds():
    for on, order in orders.items():
        ok = True
        for win, tr, delta, stepped, seeds, ch in presses:
            first = next((w for w in order if f(w, win, tr)), None)
            if first not in seeds: ok = False; break
        if ok: found.append((cn, on))
print('first-satisfying-wheel == seed:', found)
# softer: seed is among first-2 satisfying; and fraction of presses explained
best = []
for (cn, f) in conds():
    for on, order in orders.items():
        c = 0
        for win, tr, delta, stepped, seeds, ch in presses:
            first = next((w for w in order if f(w, win, tr)), None)
            c += first in seeds
        best.append((c, cn, on))
best.sort(reverse=True); print(best[:6], 'of', len(presses))
