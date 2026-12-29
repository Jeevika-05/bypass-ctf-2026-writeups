import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
cas = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for p in stepped:
        for pos, c in enumerate(CH[p]):
            cas.append(dict(id=f'{rid}.{t}', p=p, c=c, pos=pos, wp=win[p], wpn=(win[p] + delta[p]) % 26, wc=win[c], lab=delta[c] != 0,
                            xinc=tr[c][0], xoutc=tr[c][1], xinp=tr[p][0], xoutp=tr[p][1], pt=A(ch)))
for pos in (0, 1):
    S = [s for s in cas if s['pos'] == pos]
    print(f'--- child position {pos}: {len(S)} samples, {sum(s["lab"] for s in S)} stepped')
    res = []
    for pk in ('wp', 'wpn'):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for e in (-1, 0, 1):
                    for g in (-1, 0, 1):
                        for k in range(26):
                            for zs in ('c', 'p'):
                                for neg in (0, 1):
                                    ok = 0
                                    for s in S:
                                        v = (a * s[pk] + b * s['wc'] + e * s['xinc'] + g * s['xinp'] + k) % 26
                                        ok += ((v in ENG[s[zs]]) != bool(neg)) == s['lab']
                                    res.append((ok, pk, a, b, e, g, k, zs, neg))
    res.sort(reverse=True)
    print(res[:6])
    perfect = [r for r in res if r[0] == len(S)]
    print('perfect fits:', len(perfect), perfect[:10])
