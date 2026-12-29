"""Do direction / seed wheel depend on the letter signal of the current or previous keypress?"""
import json
import numpy as np
from solve import *
from walkrec import words
res = json.load(open('anychild.json'))
M_ = {m['id']: m for m in json.load(open(D+'samples.json'))['messages']}
P = []      # (old, pt, previous pt, previous windows, sq)
for k, sols in res.items():
    if len(sols) != 1: continue
    mid, i = k.split('.'); m = M_[mid]; base = sum(m['word_lengths'][:int(i)])
    prev = None
    for t, (old, sq) in enumerate(sols[0]):
        j = base + t
        P.append((old, A(m['plaintext'][j]), A(m['plaintext'][j-1]) if j else None, prev, [tuple(x) for x in sq]))
        prev = old
def sig(old, x):
    tr = {}; v = x
    for u in PATH:
        xin = v; v = (W[u][(v+old[u]) % 26] - old[u]) % 26
        tr[u] = (xin, v, (xin+old[u]) % 26, (v+old[u]) % 26)
    return v, tr
E = np.array([[i in ENG[j] for i in range(26)] for j in range(10)] + [[i < 13 for i in range(26)], [i % 2 == 0 for i in range(26)]], bool)
def search(rows, y, wheels, label):
    names = list(rows[0]); X = np.array([[r[n] for n in names] for r in rows]).T
    y = np.array(y, bool); own = E[:10][wheels]; idx = np.arange(len(y))[None, :]
    best = []
    def consider(A_, desc):
        e = (A_ ^ y).sum(1); e2 = np.minimum(e, len(y)-e); i = int(np.argmin(e2)); best.append((int(e2[i]), desc(i)))
    for k in range(26):
        for j in range(len(E)): consider(E[j][(X+k) % 26], lambda i: f'({names[i]}+{k}) in set{j}')
        consider(own[idx, (X+k) % 26], lambda i: f'({names[i]}+{k}) in ownset')
    for m in (2, 3, 5, 13):
        for t in range(1, m): consider(X % m < t, lambda i: f'{names[i]} mod {m} < {t}')
    print(label, 'n', len(y), 'pos', int(y.sum()), sorted(best)[:5])
rows, y, wh = [], [], []
for old, pt, ppt, pold, sq in P:
    if ppt is None or pold is None: continue
    cur = sig(old, pt); pre = sig(pold, ppt)
    for w, s, src in sq:
        V = {}
        for tag, (ct, tr), p_ in (('cur', cur, pt), ('prev', pre, ppt)):
            V[tag+' pt'] = p_; V[tag+' ct'] = ct
            for n, x in (('w', w), ('p', max(PAR[w], 0))):
                for i, lab in enumerate(('in', 'out', 'cin', 'cout')): V[f'{tag} {lab}[{n}]'] = tr[x][i]
                V[f'{tag} {lab}[{n}]-o'] = tr[x][3] - old[w]; V[f'{tag} cin[{n}]-o'] = tr[x][2] - old[w]
        V['pt+ow'] = pt + old[w]; V['pt-ow'] = pt - old[w]; V['ct+ow'] = cur[0] + old[w]; V['ct-ow'] = cur[0] - old[w]
        V['ppt+ow'] = ppt + old[w]; V['pct+ow'] = pre[0] + old[w]
        rows.append(V); y.append(int(s < 0)); wh.append(w)
search(rows, y, wh, 'DIRECTION')
