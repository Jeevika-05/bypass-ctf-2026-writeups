# Two Half-Rounds: L<-L^F(R); R<-R^G(L). Learn F,G from probes (plain,cipher), decode target. Tries both nibble orders, checks sha256.
import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
probes, target = j['probes'], j['target']
for hi_is_L in (True, False):
    sp = (lambda b: (b >> 4, b & 15)) if hi_is_L else (lambda b: (b & 15, b >> 4))
    jn = (lambda L, R: (L << 4) | R) if hi_is_L else (lambda L, R: (R << 4) | L)
    F, G, ok = {}, {}, True
    for p, c in probes:
        L, R = sp(p); L2, R2 = sp(c)
        f = L ^ L2; g = R ^ R2
        if F.setdefault(R, f) != f: ok = False
        if G.setdefault(L2, g) != g: ok = False
    print('hi_is_L', hi_is_L, 'consistent', ok, 'F', len(F), 'G', len(G))
    if not ok: continue
    out = bytearray(); good = True
    for c in target:
        L2, R2 = sp(c)
        if L2 not in G: good = False; break
        R = R2 ^ G[L2]
        if R not in F: good = False; break
        L = L2 ^ F[R]; out.append(jn(L, R))
    if not good: print('missing table entries'); continue
    try: ans = out.decode()
    except Exception: continue
    h = hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256']; print(ans, h)
    if h: open(sys.argv[2], 'w').write(ans); sys.exit(0)
sys.exit('no solution')
