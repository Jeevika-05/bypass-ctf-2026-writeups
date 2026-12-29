import json,itertools
e=json.load(open('page06.json'))['evidence'][0]['json'];it=e['items']
cls=[[x for x in it if x['class']==c] for c in range(5)]
def combos(cs):
    lists=[list(itertools.combinations(cls[c],e['class_counts'][c])) for c in cs]
    for pr in itertools.product(*lists):
        sel=[x for g in pr for x in g]
        yield sum(x['mass'] for x in sel),sum(x['flux'] for x in sel),sel
A={}
for m,f,sel in combos([0,1,2]): A.setdefault((m,f),[]).append(sel)
sols=[]
for m,f,sel in combos([3,4]):
    for s2 in A.get((e['total_mass']-m,e['total_flux']-f),[]): sols.append(s2+sel)
print(len(sols))
ans=','.join(sorted(x['id'] for x in sols[0]));print(ans);open('ans/6.txt','w').write(ans)
