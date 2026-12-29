import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
cas = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for c in range(1, 10):
        p = PAR[c]
        if p in stepped:
            cas.append(dict(rid=rid, t=t, p=p, c=c, wp=win[p], wpn=(win[p] + delta[p]) % 26, wc=win[c], lab=delta[c] != 0,
                            sib=[s for s in CH[p] if s != c], xinp=tr[p][0], xoutp=tr[p][1], xinc=tr[c][0], xoutc=tr[c][1]))
print(len(cas), 'cascade samples,', sum(s['lab'] for s in cas), 'stepped')
res = []
for pk in ('wp', 'wpn'):
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for e in (-1, 0, 1):           # coefficient on input letter of child
                for k in range(26):
                    for zs in ('c', 'p'):
                        for neg in (0, 1):
                            ok = 0
                            for s in cas:
                                z = s[zs]
                                v = (a * s[pk] + b * s['wc'] + e * s['xinc'] + k) % 26
                                ok += ((v in ENG[z]) != bool(neg)) == s['lab']
                            res.append((ok, pk, a, b, e, k, zs, neg))
res.sort(reverse=True)
print(res[:8])
# explicit look at which child steps when exactly one steps: compare windows
print('\nparent -> stepped child vs idle child (single-step cases):')
by = {}
for s in cas: by.setdefault((s['rid'], s['t'], s['p']), []).append(s)
for k, v in by.items():
    if len(v) == 2 and sum(x['lab'] for x in v) == 1:
        a, b = v
        st, idl = (a, b) if a['lab'] else (b, a)
        print(k, 'stepped child', st['c'], 'wc', st['wc'], 'xin', st['xinc'], 'xout', st['xoutc'], '| idle child', idl['c'], 'wc', idl['wc'], 'xin', idl['xinc'], 'xout', idl['xoutc'], '| parent win', st['wp'], '->', st['wpn'])
