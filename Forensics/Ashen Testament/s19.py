"""Stage 19: Directory Rollback (journal replay) and Polyform Foundry (exact cover)."""
import json, hashlib
o = json.load(open('work/s19/r1/observations.json'))
j = sorted(o['journal'], key=lambda e: e[0])
assert len({e[0] for e in j}) == len(j), 'duplicate sequence numbers'
fs = {k: bytearray.fromhex(v) for k, v in o['initial'].items()}; cps = {}
for e in j:
    op = e[1]
    if op == 'xor':
        _, _, name, off, h = e
        for i, x in enumerate(bytes.fromhex(h)): fs[name][off+i] ^= x
    elif op == 'rename': fs[e[3]] = fs.pop(e[2])
    elif op == 'checkpoint': cps[e[2]] = {k: bytearray(v) for k, v in fs.items()}
    elif op == 'rollback': fs = {k: bytearray(v) for k, v in cps[e[2]].items()}
    else: raise ValueError(op)
a1 = fs[o['target']].hex()
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
f = json.load(open('work/s19/r2/foundry.json'))
W, H = f['width'], f['height']
free = {(x, y) for x in range(W) for y in range(H)} - {tuple(h) for h in f['holes']}
anchors = {k: tuple(v) for k, v in f['anchors'].items()}
def orients(cells):
    out = set()
    for sw in (0, 1):
        for sx in (1, -1):
            for sy in (1, -1):
                t = [((c[1] if sw else c[0])*sx, (c[0] if sw else c[1])*sy) for c in cells]
                mx, my = min(x for x, y in t), min(y for x, y in t)
                out.add(frozenset((x-mx, y-my) for x, y in t))
    return out
place = {}
for pid, cells in f['pieces'].items():
    a = anchors[pid]; others = set(anchors.values()) - {a}
    opts = set()
    for sh in orients(cells):
        for x, y in sh:
            p = frozenset((a[0]-x+u, a[1]-y+v) for u, v in sh)
            if p <= free and not p & others: opts.add(p)
    place[pid] = opts
assert sum(len(c) for c in f['pieces'].values()) == len(free)
sols = []
def rec(left, cells, chosen):
    if len(sols) > 1: return
    if not left:
        sols.append(dict(chosen)); return
    # branch on the most constrained piece or cell
    cand = {p: [s for s in place[p] if s <= cells] for p in left}
    best = min(((len(v), [(p, s) for s in v]) for p, v in cand.items()), key=lambda t: t[0])
    if best[0] > 1:
        for c in cells:
            v = [(p, s) for p in left for s in cand[p] if c in s]
            if len(v) < best[0]: best = (len(v), v)
    for p, s in best[1]:
        chosen[p] = s; rec(left - {p}, cells - s, chosen); del chosen[p]
rec(frozenset(place), frozenset(free), {})
print('solutions', len(sols))
a2 = '|'.join(f"{p}:{','.join(f'{x}.{y}' for x, y in sorted(sols[0][p], key=lambda c: (c[1], c[0])))}" for p in sorted(sols[0]))
print(a2)
open('work/s19/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
