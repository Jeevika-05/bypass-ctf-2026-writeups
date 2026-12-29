import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
def nbrs(w):
    return ([PAR[w]] if PAR[w] >= 0 else []) + CH[w]
def is_path(S):
    S = set(S)
    if not S: return True
    deg = {w: sum(1 for n in nbrs(w) if n in S) for w in S}
    return all(d <= 2 for d in deg.values())
def endpoints(S):
    S = set(S)
    if len(S) == 1: return set(S)
    deg = {w: sum(1 for n in nbrs(w) if n in S) for w in S}
    return {w for w, d in deg.items() if d == 1}
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    assert is_path(stepped), (rid, stepped)
    presses.append((rid, t, ch, win, tr, delta, stepped, endpoints(stepped)))
print('all', len(presses), 'stepped sets are tree paths; endpoints:', [sorted(p[7]) for p in presses])
def per_wheel(w, win, tr, pt, ct):
    p = PAR[w]
    q = {'win': win[w], 'xin': tr[w][0], 'xout': tr[w][1], 'xw': (tr[w][0] + win[w]) % 26, 'wd': W[w][(tr[w][0] + win[w]) % 26], 'pt': pt, 'ct': ct, 'zero': 0, 'idx': w,
         'pwin': win[p] if p >= 0 else 0, 'depth': 0 if p < 0 else (1 if PAR[p] < 0 else (2 if PAR[PAR[p]] < 0 else 3))}
    return q
data = []
for rid, t, ch, win, tr, delta, stepped, eps in presses:
    pt = A(ch); ct = enc(pt, win)
    data.append(([per_wheel(w, win, tr, pt, ct) for w in range(10)], eps, stepped))
names = list(data[0][0][0].keys())
res = []
for a, b in itertools.permutations(names, 2):
    for c in range(26):
        ok = 0; sz = 0; exact = 0
        for per, eps, stepped in data:
            S = {w for w in range(10) if (per[w][a] - per[w][b]) % 26 == c}
            sz += len(S); ok += eps <= S; exact += (S == eps)
        res.append((ok, exact, -sz / len(data), a, b, c))
res.sort(reverse=True)
print('equality predicates: (#presses endpoints⊆S, #exact, -mean|S|, a, b, c)')
for r in res[:8]: print(r)
# membership predicates
res2 = []
qn = ['win', 'xin', 'xout', 'xw', 'wd', 'pt', 'ct', 'pwin']
for q in qn:
    for sh in range(26):
        for zs in ('self', 'parent'):
            ok = 0; sz = 0
            for per, eps, stepped in data:
                S = {w for w in range(10) if ((per[w][q] + sh) % 26) in ENG[w if zs == 'self' else max(PAR[w], 0)]}
                sz += len(S); ok += eps <= S
            res2.append((ok, -sz / len(data), q, sh, zs))
res2.sort(reverse=True); print('membership predicates:', res2[:6])
