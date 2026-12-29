import itertools
exec(open('linseed.py').read().split("def feats")[0])
def feats(P): return list(P['old'])+[P['pt'],1]
n=len(presses)
sol=[]
for k in range(0,5):
    for drop in itertools.combinations(range(n),k):
        keep=[i for i in range(n) if i not in drop]
        for choice in itertools.product(*[presses[i]['seeds'] for i in keep]):
            rows=[feats(presses[i]) for i in keep]
            if all(solve_mod(rows,[s%p for s in choice],p)[0] for p in (2,5)):
                sol.append((k,[presses[i]['id'] for i in drop])); break
    if sol: print('min drop',k,sol[:20]); break
