"""Stage 42: Single-Pass Itinerary (bitmask DP) and Signed Road Register (random spanning trees)."""
import json, hashlib, random, functools, collections
o = json.load(open('work/s42/r1/itinerary.json')); C = o['costs']; n = len(C)
pre = collections.defaultdict(int)
for a, b in o['precedence']: pre[b] |= 1 << a
@functools.lru_cache(None)
def best(last, seen):
    if seen == (1 << n) - 1: return (0, ()) if last == n-1 else (10**9, ())
    res = (10**9, ())
    for j in range(n):
        if seen >> j & 1 or C[last][j] is None or pre[j] & seen != pre[j] or (j == n-1 and seen | 1 << j != (1 << n) - 1): continue
        c, path = best(j, seen | 1 << j)
        res = min(res, (C[last][j] + c, (j,) + path))
    return res
c, path = best(0, 1)
a1 = f"{c}|{','.join(map(str, (0,) + path))}"; print(a1)
q = json.load(open('work/s42/r2/observations.json')); E = q['constraints']; rng = random.Random(12)
nodes = sorted({e[0] for e in E} | {e[1] for e in E})
for it in range(200000):
    edges = E[:]; rng.shuffle(edges); par = {x: x for x in nodes}; adj = collections.defaultdict(list)
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, d in edges:
        if f(a) != f(b): par[f(a)] = f(b); adj[a].append((b, d)); adj[b].append((a, -d))
    pos = {nodes[0]: 0}; st = [nodes[0]]
    while st:
        x = st.pop()
        for y, d in adj[x]:
            if y not in pos: pos[y] = pos[x] + d; st.append(y)
    bad = [e for e in E if pos[e[1]] - pos[e[0]] != e[2]]
    if len(bad) == 6: break
ok = False
for rev in (False, True):
    a2 = ','.join(sorted(nodes, key=pos.get, reverse=rev))
    if hashlib.sha256(a2.encode()).hexdigest() == q['answer_sha256']: ok = True; break
print(a2, ok, len(set(pos.values())), len(nodes))
open('work/s42/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
