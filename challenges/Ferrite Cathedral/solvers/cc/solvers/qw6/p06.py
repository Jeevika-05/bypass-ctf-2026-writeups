import json, zlib
d = json.load(open('work/pages/p6.json')); j = d['evidence'][0]['json']
AL = j['alphabet']; L = j['original_length']
print(len(j['records']), L, {k for k in j if k not in ('records',)})
def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for k, cb in enumerate(b, 1):
            cur.append(min(prev[k] + 1, cur[-1] + 1, prev[k - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
def cands_from(p):
    out = set()
    if len(p) == L + 1:
        bases = {p[:i] + p[i + 1:] for i in range(len(p))}
    elif len(p) == L - 1:
        bases = {p[:i] + c + p[i:] for i in range(len(p) + 1) for c in AL}
    else:
        bases = set()
    for b in bases:
        out.add(b)
        for i in range(len(b)):
            for c in AL: out.add(b[:i] + c + b[i + 1:])
    return out
res = {}
for r in j['records']:
    found = set()
    pivots = [c for c in r['copies'] if len(c) == L + 1] or [c for c in r['copies'] if len(c) == L - 1]
    for p in pivots[:1]:
        for s in cands_from(p):
            if len(s) == L and zlib.crc32(s.encode()) == r['crc32']: found.add(s)
    good = [s for s in found if all(lev(s, c) <= 2 for c in r['copies'])]
    print(r['index'], len(r['copies']), len(found), len(good), good)
    assert len(good) == 1
    res[r['index']] = good[0]
ans = ''.join(res[i] for i in sorted(res)); print(ans)
open('work/pages/a6.txt', 'w').write(ans)
