"""Stage 3: Phase Mesh (majority voting) and Threefold Budget (exhaustive)."""
import json, collections
m = json.load(open('work/s03/r1/phase-mesh.json'))
p, nodes = m['modulus'], m['nodes']
e = {}
for r in m['readings']:
    e[r['a'], r['b']] = r['delta'] % p; e[r['b'], r['a']] = -r['delta'] % p
an, av = m['anchor']
ph = {an: av}
for n in nodes:
    if n != an:
        ph[n] = collections.Counter([(av + e[an, k] + e[k, n]) % p for k in nodes if k not in (an, n)]).most_common(1)[0][0]
for it in range(30):
    new = {n: av if n == an else collections.Counter((ph[k] + e[k, n]) % p for k in nodes if k != n).most_common(1)[0][0] for n in nodes}
    if new == ph: break
    ph = new
bad = sorted(r['id'] for r in m['readings'] if (ph[r['b']] - ph[r['a']] - r['delta']) % p)
support = min(sum((ph[n] - ph[k] - e[k, n]) % p == 0 for k in nodes if k != n) for n in nodes)
print('iterations', it, 'altered', len(bad), 'of', len(m['readings']), 'min node support', support, '/', len(nodes) - 1)
a1 = ','.join(str(ph[n]) for n in nodes) + '|' + ','.join(bad)

b = json.load(open('work/s03/r2/budgets.json'))
items, B = b['items'], b['budgets']
def subsets(part):
    out = [(0, 0, 0, 0, ())]
    for it in part:
        c = it['costs']
        out += [(x+c[0], y+c[1], z+c[2], v+it['value'], s+(it['id'],)) for x, y, z, v, s in out]
    return [t for t in out if t[0] <= B[0] and t[1] <= B[1] and t[2] <= B[2]]
h = len(items) // 2
L, R = subsets(items[:h]), sorted(subsets(items[h:]), key=lambda t: -t[3])
best = (0, [])
for x, y, z, v, s in L:
    for x2, y2, z2, v2, s2 in R:
        if v + v2 < best[0]: break
        if x+x2 <= B[0] and y+y2 <= B[1] and z+z2 <= B[2]:
            cand = sorted(s + s2)
            if v + v2 > best[0] or cand < best[1]: best = (v + v2, cand)
a2 = f"{best[0]}|{','.join(best[1])}"
print(a2)
open('work/s03/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
