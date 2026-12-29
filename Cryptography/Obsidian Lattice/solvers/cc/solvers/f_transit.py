# Violet Transit: Curfew Network (adapted from Seraphite p07): Dijkstra over (node,t,energy,risk,colors,last,cp flags,voucher) + tight-path enumeration
import json, heapq, sys, collections
net = json.load(open(sys.argv[1]))['observations'][0]['json']
nodes = net['nodes']; E = net['edges']; start, end = nodes[0], nodes[-1]
cp1, cp2 = net['checkpoints']; maxE, maxR, dl = net['energy'], net['risk'], net['deadline']
pc, pd, fee = net['permit_color'], net['permit_discount'], net['change_fee']
FULL = 0
for e in E: FULL |= 1 << e[7]
out = {}
for e in E: out.setdefault(e[1], []).append(e)
def depart(t, e):
    p, a, s = e[8], e[9], e[10]
    while (t - a) % p >= s: t += 1
    return t
init = (start, 0, 0, 0, 0, -1, int(start == cp1), 0, 0)
dist = {init: 0}; pq = [(0, init)]
def nxt(st, e):
    node, t, en, rk, mask, last, f1, f2, vu = st
    _, o_, d_, toll, dur, ene, rsk, col = e[:8]
    dep = depart(t, e); arr = dep + dur
    if arr > dl or en + ene > maxE or rk + rsk > maxR: return []
    base = toll + (fee if (last != -1 and last != col) else 0)
    nf1 = f1 or int(d_ == cp1); nf2 = f2 or int(f1 and d_ == cp2)
    opts = [(base, vu, None)]
    if f1 and not vu and col == pc:
        opts.append((base - toll + max(toll - pd, 0), 1, e[0]))
    return [(c, (d_, arr, en + ene, rk + rsk, mask | (1 << col), col, nf1, nf2, v2), vid) for c, v2, vid in opts]
while pq:
    c, st = heapq.heappop(pq)
    if c > dist[st]: continue
    for e in out.get(st[0], []):
        for dc, ns, vid in nxt(st, e):
            if c + dc < dist.get(ns, 10 ** 9): dist[ns] = c + dc; heapq.heappush(pq, (c + dc, ns))
fin = [(c, s) for s, c in dist.items() if s[0] == end and s[4] == FULL and s[6] and s[7] and s[8]]
best = min(c for c, s in fin); print('min cost', best, len(dist))
rev = collections.defaultdict(list)
for st, c in dist.items():
    for e in out.get(st[0], []):
        for dc, ns, vid in nxt(st, e):
            if dist.get(ns) == c + dc: rev[ns].append((st, e, vid))
goals = [s for c, s in fin if c == best]
paths = []
def back(st, acc):
    if st == init: paths.append(acc[::-1]); return
    for pst, e, vid in rev[st]: back(pst, acc + [(e, vid, st)])
for gst in goals: back(gst, [])
print('optimal paths', len(paths))
cands = []
for p in paths:
    nodesq = [start] + [e[2] for e, _, _ in p]; arr = p[-1][2][1]; vid = [v for _, v, _ in p if v][0]
    cands.append((arr, nodesq, vid))
cands.sort(); arr, ns, vid = cands[0]; print(cands[0])
ans = '%s|%s|%d|%d' % ('>'.join(ns), vid, best, arr); print(ans)
open(sys.argv[2], 'w').write(ans)
