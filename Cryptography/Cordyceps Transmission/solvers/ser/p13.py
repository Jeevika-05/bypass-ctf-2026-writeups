import json,itertools
e=json.load(open('page13.json'))['evidence'][0]['json'];n=9
LP,RP,C=e['left_preferences'],e['right_preferences'],e['costs']
lr=[{r:k for k,r in enumerate(p)} for p in LP];rr=[{l:k for k,l in enumerate(p)} for p in RP]
best=None
for p in itertools.permutations(range(n)):
    inv=[0]*n
    for l,r in enumerate(p): inv[r]=l
    ok=True
    for l in range(n):
        for r in range(n):
            if r!=p[l] and lr[l][r]<lr[l][p[l]] and rr[r][l]<rr[r][inv[r]]: ok=False;break
        if not ok:break
    if ok:
        key=(sum(C[l][p[l]] for l in range(n)),p)
        if best is None or key<best: best=key
print(best);ans='%d|%s'%(best[0],','.join(map(str,best[1])));print(ans);open('ans/13.txt','w').write(ans)
