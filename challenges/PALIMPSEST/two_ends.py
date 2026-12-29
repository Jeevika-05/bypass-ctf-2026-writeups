import itertools
exec(open('functional.py').read().split("print(len(clean)")[0])
def ends(S):
    S = set(S)
    if len(S) == 1: return frozenset(S)
    deg = {w: sum(1 for n in ([PAR[w]] if PAR[w] >= 0 else []) + CH[w] if n in S) for w in S}
    return frozenset(w for w, d in deg.items() if d == 1)
E = [ends(c[3]) for c in clean]
def quantities(win, tr, pt):
    q = {'pt': pt, 'ct': tr[PATH[-1]][1]}
    for w in range(10):
        q[f'win{w}'] = win[w]; q[f'xin{w}'] = tr[w][0]; q[f'xout{w}'] = tr[w][1]
        q[f'xw{w}'] = (tr[w][0] + win[w]) % 26
    return q
Q = [quantities(c[0], c[1], c[2]) for c in clean]
names = list(Q[0].keys())
vals = {n: [q[n] for q in Q] for n in names}
maps = [(a, b) for a in (1, 9) for b in range(10)]
best = []
for n1, n2 in itertools.combinations_with_replacement(names, 2):
    v1, v2 = vals[n1], vals[n2]
    for (a1, b1) in maps:
        m1 = [(a1 * x + b1) % 10 for x in v1]
        for (a2, b2) in maps:
            ok = 0
            for i in range(len(E)):
                if E[i] == frozenset((m1[i], (a2 * v2[i] + b2) % 10)): ok += 1
            if ok >= 14: best.append((ok, n1, a1, b1, n2, a2, b2))
best.sort(reverse=True)
print(len(E), 'presses; best two-end fits:', best[:6])
# single-end: one endpoint always == m(q)
b1 = []
for n in names:
    for (a, b) in maps:
        ok = sum(((a * vals[n][i] + b) % 10) in E[i] for i in range(len(E)))
        b1.append((ok, n, a, b))
b1.sort(reverse=True); print('single end membership best:', b1[:5])
