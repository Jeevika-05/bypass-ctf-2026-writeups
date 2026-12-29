"""Stage 35: Parity Cathedral (error-correcting sum/product) and Interference Spectrum (list colouring B&B)."""
import json, sys
sys.path.append('.')
from gf import welch, sqrt_poly, ev
q = json.load(open('work/s35/r1/paired-shares.json')); p, deg, E = q['modulus'], q['degree_each'], q['bad_pairs']
rows = [(r['x'], r['unordered_pair']) for r in q['rows'] if r['unordered_pair']]
S = welch([(x, (u+v) % p) for x, (u, v) in rows], deg, E, p)
Pr = welch([(x, u*v % p) for x, (u, v) in rows], 2*deg, E, p)
D = [0]*(2*deg+1)
for i in range(deg+1):
    for k in range(deg+1): D[i+k] += S[i]*S[k]
R = sqrt_poly([(a - 4*b) % p for a, b in zip(D, Pr)], p); half = pow(2, -1, p)
P1 = [(s+t)*half % p for s, t in zip(S, R)]; P2 = [(s-t)*half % p for s, t in zip(S, R)]
bad = sorted(x for x, pr in rows if sorted(pr) != sorted((ev(P1, x, p), ev(P2, x, p))))
j = lambda v: ','.join(map(str, v))
lo, hi = sorted([P1, P2]); a1 = f'{j(lo)}|{j(hi)}|{j(bad)}'
print(len(bad), a1)
g = json.load(open('work/s35/r2/spectrum-graph.json')); C = g['costs']; n = len(C)
adj = [set() for _ in range(n)]
for a, b in g['edges']: adj[a].add(b); adj[b].add(a)
best = [10**9, None]
order = sorted(range(n), key=lambda v: -len(adj[v]))
def bb(k, col, cost):
    if k == n:
        vec = ''.join(str(col[i]) for i in range(n))
        if (cost, vec) < (best[0], best[1] or '~'): best[0], best[1] = cost, vec
        return
    low = 0
    for v in order[k:]:
        c = [C[v][c_] for c_ in range(4) if all(col.get(u) != c_ for u in adj[v])]
        if not c: return
        low += min(c)
    if cost + low > best[0]: return
    v = order[k]
    for c_ in sorted(range(4), key=C[v].__getitem__):
        if all(col.get(u) != c_ for u in adj[v]):
            col[v] = c_; bb(k+1, col, cost + C[v][c_]); del col[v]
bb(0, {}, 0)
a2 = f'{best[0]}|{best[1]}'; print(a2)
open('work/s35/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
