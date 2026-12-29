import json, random, hashlib, collections
j = json.load(open('work/pages/p12.json'))['evidence'][0]['json']
C = [tuple(c) for c in j['constraints']]
nodes = sorted({x for a, b, _ in C for x in (a, b)}); print(len(nodes), len(C))
best = None
random.seed(1)
for _ in range(20000):
    es = C[:]; random.shuffle(es)
    pos = {nodes[0]: 0}; changed = True; used = 0
    # grow tree
    while len(pos) < len(nodes):
        prog = False
        for a, b, d in es:  # pos[b] = pos[a] + d
            if a in pos and b not in pos: pos[b] = pos[a] + d; prog = True
            elif b in pos and a not in pos: pos[a] = pos[b] - d; prog = True
        if not prog: break
    sat = sum(1 for a, b, d in C if pos[b] - pos[a] == d)
    if best is None or sat > best[0]: best = (sat, dict(pos))
print('satisfied', best[0], 'false', len(C) - best[0])
pos = best[1]
for sign in (1, -1):
    order = sorted(nodes, key=lambda n: (sign * pos[n]))
    ans = ','.join(order); h = hashlib.sha256(ans.encode()).hexdigest()
    print(sign, ans, h == j['answer_sha256'])
    if h == j['answer_sha256']: open('work/pages/a12.txt', 'w').write(ans)
