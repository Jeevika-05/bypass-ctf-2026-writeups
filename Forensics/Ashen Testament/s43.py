"""Stage 43: Matching Vault (axis transform + 4-channel match) and Alias Notebooks (19/30 agreement)."""
import json, collections, hashlib
L = json.load(open('work/s43/r1/left-register.json'))['records']; R = json.load(open('work/s43/r1/right-register.json'))
cal = R['calibration']
def pairof(c):
    if isinstance(c, dict):
        k = list(c); return c.get('left', c.get('canonical', c[k[0]])), c.get('right', c.get('exported', c[k[1]]))
    return c
cal = [pairof(c) for c in cal]; tf = []
for j in range(5):
    cnt, i, s, off = max((c, i, s, off) for i in range(5) for s in (1, -1) for off, c in [collections.Counter(r[j] - s*l[i] for l, r in cal).most_common(1)[0]])
    print('right axis', j, '<- left', i, s, off, cnt, len(cal)); tf.append((i, s, off))
assert sorted(t[0] for t in tf) == list(range(5))
pairs = []
for l in L:
    img = [s*l['signature'][i] + off for i, s, off in tf]
    m = [r['id'] for r in R['records'] if sum(a == b for a, b in zip(img, r['signature'])) >= 4]
    assert len(m) == 1, (l['id'], m); pairs.append((l['id'], m[0]))
assert len({b for _, b in pairs}) == len(pairs)
a1 = ','.join(f'{a}:{b}' for a, b in sorted(pairs)); print(a1[:200])
o = json.load(open('work/s43/r2/observations.json'))
al = o['aliases']; items = al.items() if isinstance(al, dict) else al
loc = o['locations'].items() if isinstance(o['locations'], dict) else o['locations']
loc = list(loc); out = []
for name, obs in items:
    m = [n for n, sig in loc if sum(a == b for a, b in zip(sig, obs)) == 19]
    assert len(m) == 1, (name, m); out.append(m[0])
a2 = ','.join(out); print(a2, hashlib.sha256(a2.encode()).hexdigest() == o['answer_sha256'])
open('work/s43/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
