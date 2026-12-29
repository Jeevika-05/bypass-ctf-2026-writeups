"""Stage 48: Mutual Preference (from s07) and Violet Transit curfew route (from s14)."""
import json, itertools, heapq, collections, wave, array, math, zlib
q = json.load(open('work/s48/r1/preferences.json'))
L, R, C = q['left_preferences'], q['right_preferences'], q['costs']
lr = [{v: i for i, v in enumerate(x)} for x in L]; rr = [{v: i for i, v in enumerate(x)} for x in R]
best = None
for p in itertools.permutations(range(9)):
    cost = sum(C[i][p[i]] for i in range(9))
    if best and (cost, p) >= best: continue
    inv = [0]*9
    for i, j in enumerate(p): inv[j] = i
    if all(not (rr[j][i] < rr[j][inv[j]]) for i in range(9) for j in L[i][:lr[i][p[i]]]):
        best = (cost, p)
a1 = f"{best[0]}|{','.join(map(str, best[1]))}"
print(a1)

net = json.load(open('work/s48/r2/network.json'))
cp = net['checkpoints']
adj = collections.defaultdict(list); nodes = net['nodes']
for e in net['edges']: adj[e[1]].append(e)
colors_all = 0
for e in net['edges']: colors_all |= 1 << e[7]
heap = [(0, 0, (nodes[0],), '', nodes[0], 0, 0, -1, 0, 0)]
seen = collections.defaultdict(list)
while heap:
    cost, t, path, vid, node, stage, colors, last, en, rk = heapq.heappop(heap)
    if node == nodes[-1] and stage == 2 and colors == colors_all and vid: break
    key = (node, stage, colors, last, bool(vid))
    if any(c <= cost and tt <= t and e <= en and r <= rk for c, tt, e, r in seen[key]): continue
    seen[key].append((cost, t, en, rk))
    for eid, u, v, toll, dur, energy, risk, color, p, a, s in adj[node]:
        dep = t
        while (dep - a) % p >= s: dep += 1
        t2, en2, rk2 = dep + dur, en + energy, rk + risk
        if t2 > net['deadline'] or en2 > net['energy'] or rk2 > net['risk']: continue
        fee = net['change_fee'] if last not in (-1, color) else 0
        uses = [(toll, vid)]
        if not vid and stage >= 1 and color == net['permit_color']: uses.append((max(0, toll - net['permit_discount']), eid))
        for tl, vv in uses:
            st2 = stage + 1 if stage < 2 and v == cp[stage] else stage
            heapq.heappush(heap, (cost + tl + fee, t2, path + (v,), vv, v, st2, colors | 1 << color, color, en2, rk2))
else:
    raise SystemExit('no route')
a2 = f"{'>'.join(path)}|{vid}|{cost}|{t}"
print(a2)
open('work/s48/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
