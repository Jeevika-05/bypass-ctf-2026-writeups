"""Direction from wiring-based quantities: wiring[w][window] and signal traces through the wheels."""
import numpy as np
exec(open('big.py').read().split("def build")[0])
from solve import *
names = []; vals = []
for old, w, src, seed, y in rows:
    V = {}
    ref = {'w': w, 'p': PAR[w] if PAR[w] >= 0 else w, 'c1': CH[w][0] if CH[w] else w}
    for n, x in ref.items():
        o = old[x]
        V[f'W[{n}][o]'] = W[x][o]; V[f'WI[{n}][o]'] = WI[x][o]
        V[f'W[{n}][o]-o'] = (W[x][o] - o) % 26; V[f'WI[{n}][o]-o'] = (WI[x][o] - o) % 26
        V[f'W[{n}][-o]'] = W[x][-o % 26]
    for k in range(26):
        for tag, path, T in (('f', PATH, W), ('b', PATH[::-1], WI)):
            v = k; tr = {}
            for u in path:
                xin = v; v = (T[u][(v + old[u]) % 26] - old[u]) % 26; tr[u] = (xin, v, (xin + old[u]) % 26, (v + old[u]) % 26)
            for i, lab in enumerate(('in', 'out', 'cin', 'cout')):
                V[f'{tag}{k} {lab}[w]'] = tr[w][i]
            V[f'{tag}{k} out-in[w]'] = (tr[w][1] - tr[w][0]) % 26
            V[f'{tag}{k} end'] = v
    names = list(V); vals.append([V[n] for n in names])
X = np.array(vals).T
y = np.array([r[4] for r in rows], bool); wheels = np.array([r[1] for r in rows])
E = np.array([[i in ENG[j] for i in range(26)] for j in range(10)] + [[i < 13 for i in range(26)], [i % 2 == 0 for i in range(26)]], bool)
own = E[:10][wheels]
best = []
def consider(A_, desc):
    e = (A_ ^ y).sum(1); e2 = np.minimum(e, len(y) - e); i = int(np.argmin(e2)); best.append((int(e2[i]), desc(i)))
for j in range(len(E)):
    consider(E[j][X], lambda i: f'{names[i]} in set{j}')
consider(own[np.arange(len(y))[None, :], X], lambda i: f'{names[i]} in ownset')
rowsi = np.arange(len(y))[None, :]
for k in range(1, 26):
    consider(own[rowsi, (X + k) % 26], lambda i: f'{names[i]}+{k} in ownset')
for m in (2, 3, 5, 13):
    for t in range(1, m):
        consider(X % m < t, lambda i: f'{names[i]} mod {m} < {t}')
consider(X > X[names.index('f0 in[w]')], lambda i: 'gt')
print('n', len(y), 'neg', int(y.sum()), 'exprs', len(names))
print(sorted(best)[:6])
