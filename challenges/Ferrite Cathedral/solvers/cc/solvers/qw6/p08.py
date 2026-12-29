import json, itertools
j = json.load(open('work/pages/p8.json'))['evidence'][0]['json']
names = j['names']; cons = j['constraints']
print(len(cons), {c['kind'] for c in cons}, [k for k in j])
def ok(c, pa, pb):
    k, v = c['kind'], c['value']; df = abs(pa - pb)
    return (df == v) if k == 'distance' else (pa < pb) if k == 'before' else (df % 2 == v) if k == 'parity' else (df >= v)
sols = []
def dfs(pos, used):
    if len(pos) == 10: sols.append(dict(pos)); return
    n = names[len(pos)]
    for p in range(10):
        if p in used: continue
        pos[n] = p
        if all(ok(c, pos[c['a']], pos[c['b']]) for c in cons if c['a'] in pos and c['b'] in pos): dfs(pos, used | {p})
        del pos[n]
dfs({}, set())
print(len(sols))
s = sols[0]; ans = ','.join(sorted(s, key=s.get)); print(ans)
open('work/pages/a8.txt', 'w').write(ans)
