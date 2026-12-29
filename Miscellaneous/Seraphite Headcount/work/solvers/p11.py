import json,itertools
e=json.load(open('page11.json'))['evidence'][0]['json'];n=e['vertices'];k=e['left_size']
best=None
for rest in itertools.combinations(range(1,n),k-1):
    L=(0,)+rest;S=set(L)
    if any(sum(v in S for v in q['vertices'])!=q['left_count'] for q in e['quotas']): continue
    c=sum(w for a,b,w in e['edges'] if (a in S)!=(b in S))
    key=(c,L)
    if best is None or key<best: best=key
print(best);ans='%d|%s'%(best[0],','.join(map(str,best[1])));print(ans);open('ans/11.txt','w').write(ans)
