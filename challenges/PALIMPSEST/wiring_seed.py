import json, itertools
exec(open('functional.py').read().split("print(len(clean)")[0])
def ends(S):
    S = set(S)
    if len(S) == 1: return S
    deg = {w: sum(1 for n in ([PAR[w]] if PAR[w] >= 0 else []) + CH[w] if n in S) for w in S}
    return {w for w, d in deg.items() if d == 1}
data = [(c[2], c[0], c[1], ends(c[3]), c[4]) for c in clean]    # pt, win, tr, endpoints, id
print('presses', len(data))
best = []
for tn, T in (('wiring', W), ('inverse', WI)):
    for v in range(10):
        for c in range(26):
            for m in (10, 26):
                for off in range(m):
                    ok = sum(((T[v][(pt + c) % 26] + off) % m) in eps for pt, win, tr, eps, _ in data)
                    best.append((ok, tn, v, c, m, off))
best.sort(reverse=True)
print(best[:8])
# letter -> seed table consistency within S3 (first word): same letter same endpoint?
print('S3 word0:', [(chr(65 + d[0]), sorted(d[3])) for d in data if d[4].startswith('S3')])
# also check: is endpoint set a function of pt alone across ALL clean presses?
by = {}
for pt, win, tr, eps, i in data: by.setdefault(pt, []).append((sorted(eps), i))
print({chr(65 + k): v for k, v in by.items() if len(v) > 1})
