"""Stage 28: Anonymous Erasure Rows (interpolation) and Weighted Syntax (CYK)."""
import json, hashlib, collections, sys
sys.path.append('.')
from gf import solve
o = json.load(open('work/s28/r1/observations.json')); p = o['p']; xs = dict(o['lane_calibration'])
st = collections.defaultdict(list)
for s, lane, v in o['packets']: st[s].append((xs[lane], v))
data = []
for s in sorted(st):
    c = solve([[pow(x, i, p) for i in range(6)] + [v] for x, v in st[s]], p); assert c is not None
    data += c
a1 = bytes(data).rstrip(b'\0').decode(); print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s28/r2/parse.json')); S, t = q['symbols'], q['terminals']; n = len(t)
T = {(i, i+1): {a: (q['leaf_costs'][a][t[i]], f'{a}({t[i]})') for a in S} for i in range(n)}
for L in range(2, n+1):
    for i in range(n-L+1):
        cell = {}
        for k in range(i+1, i+L):
            for a, l, r, c in q['rules']:
                if l in T[i, k] and r in T[k, i+L]:
                    (cl, sl), (cr, sr) = T[i, k][l], T[k, i+L][r]
                    cand = (c + cl + cr, f'{a}({sl},{sr})')
                    if a not in cell or cand < cell[a]: cell[a] = cand
        T[i, i+L] = cell
cost, tree = T[0, n][q['root']]
a2 = f'{cost}|{tree}'; print(a2)
open('work/s28/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
