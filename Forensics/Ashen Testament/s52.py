"""Stage 52: Directory Rollback (from s19) and Anonymous Scans (from s30)."""
import json, hashlib, itertools, collections
o = json.load(open('work/s52/r1/observations.json'))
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
q = json.load(open('work/s52/r2/clouds.json'))
print([k for k in q], str(q['scans'])[:120])
G = [tuple(p) for p in q['global']]; res = {}
scans = q['scans'].items() if isinstance(q['scans'], dict) else [(s['id'], s['points']) for s in q['scans']]
for sid, pts in scans:
    best = []
    for axes in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            c = collections.Counter(tuple(g[a] - signs[a]*p[axes[a]] for a in range(3)) for p in pts for g in G)
            tr, n = c.most_common(1)[0]
            best.append((n, axes, signs, tr))
    best.sort(reverse=True)
    assert best[0][0] == q['matching_points'] and best[1][0] < best[0][0], best[:2]
    res[sid] = f"{sid}:{','.join(map(str, best[0][1] + best[0][2] + best[0][3]))}"
a2 = ';'.join(res[k] for k in sorted(res)); print(a2)
open('work/s52/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
