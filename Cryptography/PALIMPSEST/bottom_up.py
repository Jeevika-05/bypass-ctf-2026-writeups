import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
def quant(w, win, tr):
    q = {'win': win[w], 'xin': tr[w][0], 'xout': tr[w][1], 'xw': (tr[w][0] + win[w]) % 26, 'wired': W[w][(tr[w][0] + win[w]) % 26],
         'xwo': (tr[w][1] + win[w]) % 26, 'wiI': WI[w][tr[w][0]], 'wiO': WI[w][tr[w][1]]}
    return q
A_cls = []; B_cls = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for w in range(10):
        has_stepped_child = any(c in stepped for c in CH[w])
        rec = (rid, t, w, win, tr)
        if w in stepped and not has_stepped_child: A_cls.append(rec)
        elif w not in stepped: B_cls.append(rec)
print('bottoms (stepped, no stepped child):', len(A_cls), ' idle wheels:', len(B_cls))
# per-wheel quantities (own wheel) and also each other wheel's quantities, membership in E[own] / E[z]
results = []
qn_list = list(quant(0, rows[0][3], rows[0][4]).keys())
for qn in qn_list:
    for src in ('self', 'parent', 'child0', 'any child', 'next_in_path', 'prev_in_path'):
        for zsel in ('self', 'parent', 'src'):
            for sh in range(26):
                def pred(rec):
                    rid, t, w, win, tr = rec
                    if src == 'self': srcs = [w]
                    elif src == 'parent': srcs = [PAR[w]] if PAR[w] >= 0 else []
                    elif src == 'child0': srcs = CH[w][:1]
                    elif src == 'any child': srcs = CH[w]
                    elif src == 'next_in_path':
                        k = PATH.index(w); srcs = [PATH[k + 1]] if k + 1 < 10 else []
                    else:
                        k = PATH.index(w); srcs = [PATH[k - 1]] if k > 0 else []
                    if not srcs: return False
                    for s in srcs:
                        z = {'self': w, 'parent': PAR[w], 'src': s}[zsel]
                        if z < 0: continue
                        v = (quant(s, win, tr)[qn] + sh) % 26
                        if v in ENG[z]: return True
                    return False
                tp = sum(pred(r) for r in A_cls); fp = sum(pred(r) for r in B_cls)
                results.append((tp - fp * 0.5, tp, fp, qn, src, zsel, sh))
results.sort(reverse=True)
print('top: score tp fp ...'); [print(r) for r in results[:10]]
print('perfect (tp==all, fp==0):', [r for r in results if r[1] == len(A_cls) and r[2] == 0][:5])
