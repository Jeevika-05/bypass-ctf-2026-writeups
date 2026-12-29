import json, sys, collections, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
P = 251; probes = j['probes']; tgt = j['target']
best = None
for a in range(P):
    for p in range(5, 11):
        votes = [collections.Counter() for _ in range(p)]; d0 = collections.Counter(); total = 0
        for m, c in probes:
            d0[(c[0] - m[0]) % P] += 1
            for i in range(1, len(m)):
                votes[i % p][(c[i] - m[i] - a * c[i - 1]) % P] += 1
        ok = d0.most_common(1)[0][1] + sum(v.most_common(1)[0][1] for v in votes)
        tot = len(probes) * len(probes[0][0])
        if best is None or ok > best[0]: best = (ok, a, p, tot, [v.most_common(1)[0][0] for v in votes], d0.most_common(1)[0][0])
print(best[:4])
ok, a, p, tot, k, delta0 = best
m = [(tgt[0] - delta0) % P] + [(tgt[i] - k[i % p] - a * tgt[i - 1]) % P for i in range(1, len(tgt))]
print(m)
for off in (0, 32, 64, 65, 48):
    s = bytes((x + off) % 256 for x in m)
    h = hashlib.sha256(s).hexdigest() == j['answer_sha256']
    if h or off == 0: print(off, s, h)
    if h: open(sys.argv[2], 'wb').write(s)
