import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
orders = {'idx': list(range(10)), 'path': PATH, 'path_rev': PATH[::-1], 'bfs_rev': list(range(9, -1, -1)), 'dfs': [0, 1, 3, 7, 8, 4, 9, 2, 5, 6], 'post': [7, 8, 3, 9, 4, 1, 5, 6, 2, 0],
          'leaves_first': [5, 6, 7, 8, 9, 3, 4, 2, 1, 0]}
# explained-by-first-child rule: seeds = stepped wheels not explained
def explained(w, stepped, win, delta):
    p = PAR[w]
    if p < 0 or p not in stepped: return False
    if CH[p][0] != w: return False
    return ((win[p] + delta[p]) % 26) not in ENG[p]
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    seeds = {w for w in stepped if not explained(w, stepped, win, delta)}
    pt = A(ch); ct = enc(pt, win)
    q = {'pt': pt, 'ct': ct, 't': t}
    agg = {'win': win, 'xin': [tr[w][0] for w in range(10)], 'xout': [tr[w][1] for w in range(10)], 'xw': [(tr[w][0] + win[w]) % 26 for w in range(10)],
           'wd': [W[w][(tr[w][0] + win[w]) % 26] for w in range(10)]}
    for an, v in agg.items():
        q[f'sum_{an}'] = sum(v); q[f'alt_{an}'] = sum(x * (1 if i % 2 == 0 else -1) for i, x in enumerate(v))
        q[f'wsum_{an}'] = sum(i * x for i, x in enumerate(v)); q[f'xor_{an}'] = 0
        for x in v: q[f'xor_{an}'] ^= x
        q[f'sumpath_{an}'] = sum(i * v[PATH[i]] for i in range(10))
        q[f'sumeng_{an}'] = sum(1 for i in range(10) if v[i] in ENG[i])
        q[f'sumsq_{an}'] = sum(x * x for x in v)
        q[f'prod_{an}_mod'] = 1
        for x in v: q[f'prod_{an}_mod'] = (q[f'prod_{an}_mod'] * (x + 1)) % 997
    q['engcount_all'] = sum(1 for w in range(10) if win[w] in ENG[w])
    q['pt+sumwin'] = pt + sum(win); q['ct+sumwin'] = ct + sum(win); q['pt*3+ct'] = pt * 3 + ct
    presses.append((seeds, stepped, q))
names = list(presses[0][2].keys())
print('seeds per press', [sorted(p[0]) for p in presses])
hits = []
for n in names:
    for m in (10, 26, 9, 11, 13, 20, 52, 5, 7):
        for a in range(1, m):
            for c in range(m):
                for on, order in orders.items():
                    if all(order[(a * p[2][n] + c) % m % 10] in p[0] for p in presses): hits.append((n, m, a, c, on))
print('pointer hits (seed set):', hits[:10], len(hits))
hits = []
for n in names:
    for m in (10, 26, 52, 9, 11, 13):
        for a in range(1, m):
            for c in range(m):
                for on, order in orders.items():
                    if sum(order[(a * p[2][n] + c) % m % 10] in p[0] for p in presses) >= 17: hits.append((n, m, a, c, on))
print('>=17/21 hits:', hits[:10], len(hits))
