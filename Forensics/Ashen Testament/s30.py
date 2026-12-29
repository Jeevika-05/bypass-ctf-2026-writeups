"""Stage 30: Column Cipher (substitution + 7-position permutation) and Anonymous Scans (signed-permutation voting)."""
import json, hashlib, itertools, collections
o = json.load(open('work/s30/r1/observations.json'))
def learn(pairs):
    perm, subs = [], {}
    for j in range(7):
        for i in range(7):
            m = {}
            if all(m.setdefault(p[k+i], c[k+j]) == c[k+j] for p, c in pairs for k in range(0, len(p), 7)):
                perm.append(i)
                for a, b in m.items(): assert subs.setdefault(a, b) == b
                break
        else: return None
    return perm, subs
for pairs in (o['probes'], [(b, a) for a, b in o['probes']]):
    got = learn(pairs)
    if not got: continue
    perm, subs = got; inv = {v: k for k, v in subs.items()}; t = o['target']; out = ''
    for k in range(0, len(t), 7):
        block = [None]*7
        for j in range(7): block[perm[j]] = inv[t[k+j]]
        out += ''.join(block)
    a1 = out[:o['length']]
    if hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256']: break
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s30/r2/clouds.json'))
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
open('work/s30/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
