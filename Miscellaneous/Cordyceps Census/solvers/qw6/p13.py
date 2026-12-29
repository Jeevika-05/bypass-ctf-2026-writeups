import json, hashlib, collections
j = json.load(open('work/pages/p13.json'))['evidence'][0]['json']
for sgn in (1, -1):
    src = collections.defaultdict(set)
    for s, r, cells in j['records']:
        for i, v in enumerate(cells):
            src[(s + (i + sgn * r) % 16) % 101].add(v)
    conflicts = [k for k, v in src.items() if len(v) > 1]
    print(sgn, 'known', len(src), 'conflicts', len(conflicts), 'missing', [i for i in range(101) if i not in src and i in j['indices']])
    if all(i in src for i in j['indices']) and not conflicts:
        ans = ','.join(str(next(iter(src[i]))) for i in j['indices'])
        ok = hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256']; print(ans, ok)
        if ok: open('work/pages/a13.txt', 'w').write(ans)
