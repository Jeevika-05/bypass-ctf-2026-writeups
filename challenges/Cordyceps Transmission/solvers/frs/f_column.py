import json, sys, itertools, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']; AL = j['alphabet']; pr = j['probes']; tg = j['target']
print([len(a) for a, b in pr][:3], len(tg), j['length'])
sols = []
for perm in itertools.permutations(range(7)):   # cipher[blk*7 + perm[i]] = sigma(plain[blk*7 + i])
    mp = {}; ok = True
    for a, b in pr:
        for blk in range(0, len(a) - len(a) % 7, 7):
            for i in range(7):
                p = a[blk + i]; c = b[blk + perm[i]]
                if mp.setdefault(p, c) != c: ok = False; break
            if not ok: break
        if not ok: break
    if ok and len(set(mp.values())) == len(mp): sols.append((perm, mp))
print(len(sols), 'consistent permutations')
for perm, mp in sols:
    inv = {v: k for k, v in mp.items()}; out = []
    for blk in range(0, len(tg) - len(tg) % 7, 7):
        plain = [None] * 7
        for i in range(7): plain[i] = inv.get(tg[blk + perm[i]], '?')
        out += plain
    msg = ''.join(out); print(perm, msg)
    for cut in (j['length'],):
        if hashlib.sha256(msg[:cut].encode()).hexdigest() == j['answer_sha256']:
            open(sys.argv[2], 'w').write(msg[:cut]); print('OK')
