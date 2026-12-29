"""Stage 14: State Echo (Mealy machine by constraint propagation) and Violet Transit (constrained route)."""
import json, heapq, collections, hashlib, zlib
m = json.load(open('work/s14/r1/compound-traces.json')); rec = json.load(open('work/s14/r1/recording.json'))
S, A, T = m['states'], m['input_symbols'], m['traces']
out = {}
for t in T:
    assert out.setdefault((t['start'], t['inputs'][0]), t['outputs'][0]) == t['outputs'][0]
print('outputs known', len(out))
# majority second output for each (start, in0, in1) narrows next(start, in0)
votes = collections.defaultdict(collections.Counter)
for t in T: votes[t['start'], t['inputs'][0], t['inputs'][1]][t['outputs'][1]] += 1
dom = {(s, a): set(S) for s in S for a in A}
for (s, a, b), c in votes.items():
    best = c.most_common(2)
    if len(best) == 1 or best[0][1] > best[1][1]:
        dom[s, a] &= {q for q in S if out[q, b] == best[0][0]}
print('domain sizes', collections.Counter(len(d) for d in dom.values()))
def consistent(nx, t):
    s = t['start']
    for i, c in enumerate(t['inputs']):
        if i != 1 and out[s, c] != t['outputs'][i]: return False
        if (s, c) not in nx: return True
        s = nx[s, c]
    return s == t['end']
def propagate(dom):
    while True:
        nx = {k: next(iter(v)) for k, v in dom.items() if len(v) == 1}
        if not all(consistent(nx, t) for t in T): return None
        changed = False
        for k, v in dom.items():
            if len(v) > 1:
                keep = {q for q in v if all(consistent({**nx, k: q}, t) for t in T if t['start'] == k[0] or True)}
                if keep != v:
                    if not keep: return None
                    dom[k] = keep; changed = True
        if not changed: return dom
def search(dom):
    dom = propagate(dom)
    if dom is None: return
    free = [k for k, v in dom.items() if len(v) > 1]
    if not free:
        yield {k: next(iter(v)) for k, v in dom.items()}; return
    k = min(free, key=lambda k: len(dom[k]))
    for q in sorted(dom[k]):
        d = {a: set(b) for a, b in dom.items()}; d[k] = {q}
        yield from search(d)
def decode(nx):
    s, text = rec['initial'], ''
    for byte in rec['encoded']:
        cs = [c for c in A if out[s, c] == byte]
        if len(cs) != 1: return None
        text += cs[0]; s = nx[s, cs[0]]
    return text if s == rec['terminal'] and zlib.crc32(text.encode()) == rec['crc32'] else None
for nx in search(dom):
    text = decode(nx)
    if text:
        table = '\n'.join(f'{s},{a},{out[s, a]},{nx[s, a]}' for s in S for a in A)
        a1 = text + '|' + hashlib.sha256(table.encode()).hexdigest()
        break
print(a1)
net = json.load(open('work/s14/r2/network.json'))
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
open('work/s14/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
