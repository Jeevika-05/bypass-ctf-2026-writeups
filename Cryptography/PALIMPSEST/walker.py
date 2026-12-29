import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
presses = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    presses.append((rid, t, win, tr, delta, stepped))
def neighbors(w, prio):
    par = [PAR[w]] if PAR[w] >= 0 else []
    ch = CH[w]
    if prio == 'parent_first': return par + ch
    if prio == 'child_first': return ch + par
    if prio == 'child_rev_parent_first': return par + ch[::-1]
    if prio == 'child_rev_child_first': return ch[::-1] + par
    if prio == 'idx': return sorted(par + ch)
    if prio == 'idx_rev': return sorted(par + ch, reverse=True)
def walk(s, win, tr, delta, cont, prio, branch):
    vis = [s]; frontier = [s]
    while frontier:
        v = frontier.pop(0)
        old = win[v]
        new = (win[v] + (delta[v] if delta[v] else 1)) % 26    # assume +1 for unknown (stepping dir doesn't matter for membership approx)
        cond = {'new∉E': new not in ENG[v], 'new∈E': new in ENG[v], 'old∉E': old not in ENG[v], 'old∈E': old in ENG[v],
                'xin∉E': tr[v][0] not in ENG[v], 'xin∈E': tr[v][0] in ENG[v], 'xout∉E': tr[v][1] not in ENG[v], 'xout∈E': tr[v][1] in ENG[v], 'always': True}[cont]
        if not cond: continue
        nb = [n for n in neighbors(v, prio) if n not in vis]
        if branch == 'first': nb = nb[:1]
        for n in nb:
            vis.append(n); frontier.append(n)
    return set(vis)
res = []
for cont in ('new∉E', 'new∈E', 'old∉E', 'old∈E', 'xin∉E', 'xin∈E', 'xout∉E', 'xout∈E', 'always'):
    for prio in ('parent_first', 'child_first', 'child_rev_parent_first', 'child_rev_child_first', 'idx', 'idx_rev'):
        for branch in ('first', 'all'):
            expl = 0; miss = []
            for rid, t, win, tr, delta, stepped in presses:
                ok = any(walk(s, win, tr, delta, cont, prio, branch) == stepped for s in stepped)
                expl += ok
                if not ok: miss.append(f'{rid}.{t}')
            res.append((expl, cont, prio, branch, miss))
res.sort(key=lambda r: -r[0])
for r in res[:8]: print(r[:4], 'missed:', r[4])
