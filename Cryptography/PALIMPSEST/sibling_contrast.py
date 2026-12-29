import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
pairs = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for p in stepped:
        kids = CH[p]
        if len(kids) == 2 and sum(k in stepped for k in kids) == 1:
            st = next(k for k in kids if k in stepped); idl = next(k for k in kids if k not in stepped)
            pairs.append((rid, t, p, st, idl, win, tr, delta))
print(len(pairs), 'contrast pairs')
def quants(c, p, win, tr, delta):
    q = {'win': win[c], 'xin': tr[c][0], 'xout': tr[c][1], 'xw': (tr[c][0] + win[c]) % 26, 'wd': W[c][(tr[c][0] + win[c]) % 26], 'xwo': (tr[c][1] + win[c]) % 26,
         'pwin': win[p], 'pnew': (win[p] + delta[p]) % 26, 'pxin': tr[p][0], 'pxout': tr[p][1], 'pxw': (tr[p][0] + win[p]) % 26, 'pwd': W[p][(tr[p][0] + win[p]) % 26]}
    return q
res = []
qn_list = list(quants(1, 0, pairs[0][5], pairs[0][6], pairs[0][7]).keys())
for qn in qn_list:
    for sh in range(26):
        for zs in ('c', 'p', 'sib'):
            for mode in ('member', 'greater', 'less', 'parity'):
                ok = 0
                for rid, t, p, st, idl, win, tr, delta in pairs:
                    def val(c, other):
                        q = quants(c, p, win, tr, delta)[qn]
                        return (q + sh) % 26
                    zst = {'c': st, 'p': p, 'sib': idl}[zs]; zid = {'c': idl, 'p': p, 'sib': st}[zs]
                    if mode == 'member':
                        a = val(st, idl) in ENG[zst]; b = val(idl, st) in ENG[zid]
                        ok += (a and not b)
                    elif mode == 'greater':
                        ok += val(st, idl) > val(idl, st)
                    elif mode == 'less':
                        ok += val(st, idl) < val(idl, st)
                    else:
                        ok += (val(st, idl) % 2 == 0) and (val(idl, st) % 2 == 1)
                res.append((ok, qn, sh, zs, mode))
res.sort(reverse=True)
print(res[:10])
print('first child (lower index) stepped in', sum(p[3] < p[4] for p in pairs), 'of', len(pairs))
