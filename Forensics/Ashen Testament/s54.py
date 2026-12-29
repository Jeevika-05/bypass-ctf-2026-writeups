"""Stage 54: Projection Calc (from s26) and Blackout Timetable (from s13)."""
import json, heapq, collections, random, itertools, sys
sys.path.append('.')
from gf import solve
q = json.load(open('work/s54/r1/projection.json')); W, H = q['width'], q['height']; P = 10007
tot = [[1 if i // W == r else 0 for i in range(W*H)] + [q['row_totals'][r]] for r in range(H)]
tot += [[1 if i % W == c else 0 for i in range(W*H)] + [q['column_totals'][c]] for c in range(W)]
ms = q['measurements']; rng = random.Random(8)
while True:
    x = solve(tot + [m['mask'] + [m['reading']] for m in rng.sample(ms, 25)], P)
    if x is None or any(v > q['max_cell'] for v in x): continue
    bad = [m['id'] for m in ms if sum(a*b for a, b in zip(m['mask'], x)) != m['reading']]
    if len(bad) == q['faults'] and all(sum(r[i]*x[i] for i in range(W*H)) == r[-1] for r in tot): break
a1 = ''.join(map(str, x)) + '|' + ','.join(sorted(bad)); print(a1)
g = json.load(open('work/s54/r2/gate-experiments.json')); net = json.load(open('work/s54/r2/network.json'))
lo, hi = g['period_range']; sched = {}
for gate in g['gates']:
    fits = [(p, a, s) for p in range(lo, hi+1) for a in range(p) for s in range(1, p)
            if sum(((t-a) % p < s) != bool(v) for t, v in gate['observations']) == gate['faults']]
    assert len(fits) == 1, (gate['gate'], fits)
    sched[gate['gate']] = fits[0]
print({k: v for k, v in net.items() if k not in ('nodes', 'edges')})
cp = net['checkpoints']
adj = collections.defaultdict(list)
for e in net['edges']: adj[e[1]].append(e)
start, goal = net['nodes'][0], net['nodes'][-1]
def mark(n, m): return m | (1 if n == cp[0] else 0) | (2 if n == cp[1] else 0)
heap = [(0, 0, (start,), '', start, mark(start, 0), 0, -1, 0, 0)]
seen = collections.defaultdict(list)
while heap:
    cost, t, path, vid, node, cm, colors, last, en, rk = heapq.heappop(heap)
    if node == goal and cm == 3 and colors == 15 and vid:
        break
    key = (node, cm, colors, last, bool(vid))
    if any(c <= cost and tt <= t and e <= en and r <= rk for c, tt, e, r in seen[key]): continue
    seen[key].append((cost, t, en, rk))
    for eid, u, v, toll, dur, energy, risk, color, gate in adj[node]:
        p, a, s = sched[gate]
        dep = t
        while (dep - a) % p >= s: dep += 1
        t2, en2, rk2 = dep + dur, en + energy, rk + risk
        if t2 > net['deadline'] or en2 > net['energy'] or rk2 > net['risk']: continue
        fee = net['change_fee'] if last not in (-1, color) else 0
        uses = [(toll, vid)]
        if not vid and cm & 1 and color == net['permit_color']: uses.append((max(0, toll - net['permit_discount']), eid))
        for tl, vv in uses:
            heapq.heappush(heap, (cost + tl + fee, t2, path + (v,), vv, v, mark(v, cm), colors | 1 << color, color, en2, rk2))
else:
    raise SystemExit('no route')
a2 = ';'.join(f'{k}:{sched[k][0]},{sched[k][1]},{sched[k][2]}' for k in sorted(sched)) + f"|{'>'.join(path)}|{vid}|{cost}|{t}"
print(a2)
open('work/s54/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
