"""Stage 13: Stripe Morgue (error-correcting interpolation per group) and Blackout Timetable (constrained route)."""
import json, glob, os, struct, zlib, heapq, collections, sys
sys.path.append('.')
from gf import welch
groups = collections.defaultdict(list)
for f in glob.glob('work/s13/r1/shards/*.bin'):
    b = open(f, 'rb').read()
    groups[b[:10]].append((os.path.basename(f)[:-4], b[10], struct.unpack('>20H', b[11:])))
chunks, bad = {}, []
for tag, sh in groups.items():
    cols = [welch([(x, v[c]) for _, x, v in sh], 7, 2, 257) for c in range(20)]
    frame = bytes(cols[c][r] for r in range(8) for c in range(20))
    n = frame[1]
    assert struct.unpack('>I', frame[2+n:6+n])[0] == zlib.crc32(frame[:2+n])
    chunks[frame[0]] = frame[2:2+n].decode()
    for sid, x, v in sh:
        if any(sum(cols[c][i]*x**i for i in range(8)) % 257 != v[c] for c in range(20)): bad.append(sid)
print('groups', len(groups), sorted(chunks), 'bad', len(bad))
a1 = ''.join(chunks[i] for i in sorted(chunks)) + '|' + ','.join(sorted(bad))
print(a1)
g = json.load(open('work/s13/r2/gate-experiments.json')); net = json.load(open('work/s13/r2/network.json'))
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
open('work/s13/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
