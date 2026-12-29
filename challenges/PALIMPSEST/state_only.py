import itertools
exec(open('functional.py').read().split("print(len(clean)")[0])
def ends(S):
    S = set(S)
    if len(S) == 1: return set(S)
    deg = {w: sum(1 for n in ([PAR[w]] if PAR[w] >= 0 else []) + CH[w] if n in S) for w in S}
    return {w for w, d in deg.items() if d == 1}
def fwd(w, x):   # steps until window in E[w], moving +1 (0 if already in)
    return next(k for k in range(26) if (x + k) % 26 in ENG[w])
def bwd(w, x):
    return next(k for k in range(26) if (x - k) % 26 in ENG[w])
print('press stepped ends | engaged | fwd dist | bwd dist')
for win, tr, pt, st, i in clean:
    print(f'{i:6s} {sorted(st)!s:14s} {sorted(ends(st))!s:8s}', ''.join('E' if win[w] in ENG[w] else '.' for w in range(10)),
          [fwd(w, win[w]) for w in range(10)], [bwd(w, win[w]) for w in range(10)])
